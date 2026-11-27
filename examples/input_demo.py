name = input("What's your name? ")
repetitions = int(input("How many greetings? "))
print("Name:", name)
print("Characters:", len(name))
print("Reversed:", name[::-1])
print("Case check:", name == "ALex🙂")
for index in range(repetitions):
    print(f"{index + 1}. Hello, {name}!")
