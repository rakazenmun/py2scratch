const assert = require("node:assert/strict");
const {execFileSync, spawnSync} = require("node:child_process");
const {mkdtempSync, readFileSync, rmSync, writeFileSync} = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const {setTimeout: wait} = require("node:timers/promises");
const parse = require("scratch-parser");
const {ScratchStorage} = require("scratch-storage");
const VirtualMachine = require("scratch-vm");

const root = __dirname;
const python = process.env.PYTHON || "python";
const cli = path.join(root, "py2scratch.py");
const showcaseParts = execFileSync(python, [path.join(root, "split_showcase.py")], {encoding: "utf8"})
    .trim().split("\n");
const fixtures = [
    ["examples/demo.py", ["--native"]],
    ["examples/demo.py", []],
    ["examples/recursion_demo.py", []],
    ["examples/collections_demo.py", []],
    ["examples/dictionary_demo.py", []],
    ["examples/loops_demo.py", []],
    ["examples/language_demo.py", []],
    ["tests/calls_and_keywords.py", []],
    ["tests/context_and_delegation.py", []],
    ["tests/patterns_and_builtins.py", []],
    ["tests/multiple_inheritance.py", []],
    ["tests/imports_and_formats.py", []],
    ["tests/heap_liveness.py", []],
    ["tests/wide_integers.py", []],
    ["tests/competition_library.py", []],
    ["tests/contest_types.py", []],
    ["tests/containers_and_decorators.py", []],
    ["tests/postponed_annotations.py", []],
    ["tests/time_unicode.py", []],
    ["tests/portable_types.py", []],
    ["tests/portable_tools.py", []],
    ["tests/tokenization.py", []],
    ["tests/fstring_tokenization.py", []],
    ["tests/compression.py", []],
    ["examples/contest_demo.py", [], "examples/contest_demo.in"],
    ["tests/text_streams.py", [], "tests/text_streams.in"],
    ["tests/random_state.py", []],
    ["tests/extended_math.py", []],
    ["tests/numeric_api_expansion.py", []],
    ["tests/data_modules.py", []],
    ["tests/config_mappings.py", []],
    ["tests/fractions_and_copy.py", []],
    ["tests/portable_modules.py", []],
    ["tests/stdlib_formats.py", []],
    ["tests/stdlib_protocols.py", []],
    ["tests/stdlib_text.py", []],
    ["tests/format_and_encoding_apis.py", []],
    ["tests/calendar_csv_diff.py", []],
    ["tests/path_files.py", []],
    ["tests/path_extended.py", []],
    ["tests/shlex_extended.py", []],
    ["tests/stream_apis.py", []],
    ["tests/file_compression_apis.py", []],
    ["tests/reflection_context.py", []],
    ["tests/reflection_extended.py", []],
    ["tests/exception_tracebacks.py", []],
    ["tests/date_time_apis.py", []],
    ["tests/enum_apis.py", []],
    ["tests/int_bytes_and_regex_scanner.py", []],
    ["tests/uuid_names.py", []],
    ["tests/typing_apis.py", []],
    ["tests/typed_io_and_struct_time.py", []],
    ["tests/decimal_apis.py", []],
    ["tests/decimal_extended.py", []],
    ["tests/ipaddress_extended.py", []],
    ["tests/argparse_extended.py", []],
    ["tests/logging_extended.py", []],
    ["tests/unittest_extended.py", []],
    ["tests/dataclasses_extended.py", []],
    ["tests/object_protocols_extended.py", []],
    ["examples/stdlib_demo.py", []],
    ["examples/showcase.py", ["--presentation"]],
    ...showcaseParts.map(name => [name, ["--presentation"]]),
];

function validate(bytes) {
    return new Promise((resolve, reject) => {
        parse(bytes, false, (error, payload) => {
            if (error) {
                reject(error);
                return;
            }
            const [project, archive] = payload;
            assert.deepEqual(project.extensions, [], "projects must use standard Scratch blocks");
            assert.ok(project.targets[0].isStage);
            for (const target of project.targets) {
                for (const costume of target.costumes) {
                    assert.ok(archive.file(costume.md5ext), `missing costume ${costume.md5ext}`);
                }
            }
            resolve();
        });
    });
}

async function runProject(vm, timeLimit = 30000) {
    vm.greenFlag();
    const deadline = Date.now() + timeLimit;
    while (vm.runtime.threads.length) {
        if (Date.now() >= deadline) throw new Error(`Scratch execution exceeded ${timeLimit / 1000} seconds; last output: ${JSON.stringify(vm.runtime.getTargetForStage().variables.output_list.value.slice(-3)).slice(0, 800)}`);
        await wait(25);
    }
    return vm.runtime.getTargetForStage().variables;
}

async function testInput(vm, source, output, sessions, options = []) {
    execFileSync(python, [cli, ...options, source, output]);
    const bytes = readFileSync(output);
    await validate(bytes);
    const log = console.log;
    try {
        console.log = (...args) => {
            if (!args.join(" ").includes("No rendering module present; cannot load costume")) log(...args);
        };
        await vm.loadProject(bytes);
    } finally {
        console.log = log;
    }
    for (const answers of sessions) {
        const prompts = [];
        const onQuestion = prompt => {
            if (prompt === null) return;
            prompts.push(prompt);
            const answer = answers[prompts.length - 1];
            if (answer !== undefined) setImmediate(() => vm.runtime.emit("ANSWER", answer));
        };
        vm.runtime.on("QUESTION", onQuestion);
        try {
            const state = await runProject(vm);
            assert.equal(prompts.length, answers.length, "the project should wait for each answer");
            const expected = execFileSync(python, [source], {
                input: answers.join("\n") + "\n",
                encoding: "utf8",
                env: {...process.env, PYTHONIOENCODING: "utf-8", TZ: "UTC"},
            }).replace(/\r\n/g, "\n");
            const actual = prompts.join("") + state.output_list.value.join("\n") + "\n";
            assert.equal(actual, expected, JSON.stringify(answers));
        } finally {
            vm.runtime.off("QUESTION", onQuestion);
        }
    }
    const mode = options.includes("--presentation") ? " (presentation)" : "";
    console.log(`Passed ${path.basename(source)} with Scratch question and answer events${mode}`);
}

async function main() {
    const temporary = mkdtempSync(path.join(os.tmpdir(), "verify-pyscratch-"));
    const vm = new VirtualMachine();
    vm.attachStorage(new ScratchStorage());
    vm.setTurboMode(true);
    vm.start();
    try {
        const selection = process.argv.slice(2).map(name =>
            fixtures.some(([fixture]) => fixture === name) ? name :
                fixtures.some(([fixture]) => fixture === "examples/" + name) ? "examples/" + name : name
        );
        const partModules = showcaseParts.flatMap(name => {
            const src = path.join(root, name);
            return execFileSync(python, [src], {encoding: "utf8"}).split("\n")
                .filter(line => line.includes(" | ")).map(line => line.split(" | ",1)[0]);
        }).sort();
        const moduleNames = execFileSync(python,[path.join(root,"show_modules.py")],{encoding:"utf8"}).trim().split(/\r?\n/);
        assert.deepEqual(partModules,moduleNames);
        for (const [name, options, stdinName] of fixtures) {
            if (selection.length && !selection.includes(name)) continue;
            const showcase = /^examples\/showcase(?:_part\d+)?\.py$/.test(name);
            const fullShowcase = name === "examples/showcase.py";
            const source = path.join(root, name);
            const output = path.join(temporary, "project.sb3");
            let stdinPath = stdinName && path.join(root, stdinName);
            if (showcase) {
                stdinPath = path.join(temporary, "empty.in");
                writeFileSync(stdinPath, "");
            }
            const inputOptions = stdinPath ? ["--stdin-file", stdinPath] : [];
            execFileSync(python, [cli, ...options, ...inputOptions, source, output]);
            const bytes = readFileSync(output);
            await validate(bytes);
            await vm.loadProject(bytes);
            const expected = execFileSync(python, [source], {encoding: "utf8",
                input: stdinPath && readFileSync(stdinPath),
                env: {...process.env, PYTHONIOENCODING: "utf-8", TZ: "UTC"}}).replace(/\r\n/g, "\n").replace(/\n$/, "");
            const first = await runProject(vm, showcase || name.endsWith("compression.py") || name.endsWith("file_compression_apis.py") || name.endsWith("portable_types.py") || name.endsWith("tokenization.py") || name.endsWith("config_mappings.py") || name.endsWith("numeric_api_expansion.py") || name.endsWith("calendar_csv_diff.py") || name.endsWith("argparse_extended.py") || name.endsWith("logging_extended.py") || name.endsWith("unittest_extended.py") || name.endsWith("reflection_extended.py") || name.endsWith("exception_tracebacks.py") || name.endsWith("uuid_names.py") || name.endsWith("typed_io_and_struct_time.py") || name.endsWith("decimal_extended.py") || name.endsWith("ipaddress_extended.py") ? 120000 : 30000);
            assert.equal(first.output_list.value.join("\n"), expected, name);
            if (showcase) {
                const supported = execFileSync(python, [path.join(root, "show_modules.py")], {encoding: "utf8"})
                    .trim().split(/\r?\n/);
                const displayed = first.output_list.value.filter(line => line.includes(" | "))
                    .map(line => line.split(" | ", 1)[0]).sort();
                if (fullShowcase) assert.deepEqual(displayed, supported, "full showcase needs exactly one result for every bundled module");
                else {
                    const expectedModules = expected.split("\n").filter(line => line.includes(" | ")).map(line => line.split(" | ",1)[0]).sort();
                    assert.deepEqual(displayed, expectedModules);
                }
                const projectSize = Buffer.byteLength(vm.toJSON());
                if (!fullShowcase) assert.ok(projectSize < 5000000, `running the showcase part should retain a shareable project size (got ${projectSize} bytes)`);
                console.log(`Showcase project size after execution: ${projectSize} bytes`);
            }
            if (name.endsWith("heap_liveness.py")) {
                assert.ok(Object.values(first).find(variable => variable.name === "_gc_epoch").value > 1, "test must run multiple collections");
                assert.ok(Object.values(first).find(variable => variable.name === "frame_env").value.length < 350, "dead frames should be reused");
                const second = await runProject(vm);
                assert.equal(second.output_list.value.join("\n"), expected, "green flag should reset project");
            }
            if (stdinPath) {
                assert.equal(vm.runtime.targets.length, 1, "embedded input should need no keyboard sprite");
                const second = await runProject(vm, showcase ? 60000 : 30000);
                assert.equal(second.output_list.value.join("\n"), expected, "green flag should rewind stdin");
            }
            if (name.endsWith("fractions_and_copy.py")) {
                const second = await runProject(vm);
                assert.equal(second.output_list.value.join("\n"), expected, "dynamic attributes should reset cleanly");
            }
            console.log(`Passed ${name}${options.includes("--native") ? " (direct blocks)" : options.includes("--presentation") ? " (presentation)" : ""}`);
        }
        if (selection.length && !selection.includes("--extra")) return;
        const rejected = path.join(temporary, "unsupported.py");
        const unused = path.join(temporary, "unused.sb3");
        await testInput(vm, path.join(root, "examples/input_demo.py"), unused, [
            ["ALex🙂ΓςİＡ漢𐐀", "2"],
            ["ALex🙂", "001"],
            ["alex🙂", "0"],
            ["\u1c89\u1c8a\ua7cb\u0264\ua7cc\ua7cd", "0"],
        ]);
        const unprompted = path.join(temporary, "unprompted.py");
        writeFileSync(unprompted, "print(input())\n");
        await testInput(vm, unprompted, unused, [["001"], [""]]);
        await testInput(vm, unprompted, unused, [["ALex🙂"], ["001"]], ["--presentation"]);
        writeFileSync(rejected, "async def example():\n    pass\n");
        const check = spawnSync(python, [cli, rejected, unused], {encoding: "utf8"});
        assert.equal(check.status, 1);
        assert.match(check.stderr, /unsupported\.py:1:.*AsyncFunctionDef/);
        const errors = path.join(temporary, "errors.py");
        writeFileSync(errors, 'def broken():\n    return [1][4]\n\nbroken()\n');
        execFileSync(python, [cli, errors, unused]);
        await vm.loadProject(readFileSync(unused));
        const failed = await runProject(vm);
        assert.match(failed.output_list.value.join("\n"), /IndexError:.*\[errors\.py:2\]/);
        console.log("Passed compiler diagnostics and runtime exception location");
    } finally {
        vm.quit();
        rmSync(temporary, {recursive: true, force: true});
    }
}

main().catch(error => {
    console.error(error);
    process.exitCode = 1;
});
