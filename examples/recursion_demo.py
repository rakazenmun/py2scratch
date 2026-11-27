def fibonacci(n):
    if n <= 1:
        return n
    previous = fibonacci(n - 1)
    return previous + fibonacci(n - 2)


print(fibonacci(6))
