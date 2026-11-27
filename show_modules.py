from pyscratch_compiler.python_bytecode import STDLIB


if __name__ == "__main__":
    for name in sorted(STDLIB):
        print(name)
