def sum_to(n):
    total = 0
    for i in range(n, 0, -1):
        if i == 3:
            continue
        if i == 1:
            break
        total = total + i
    else:
        total = total + 100
    return total


print(sum_to(5))
for i in range(0):
    print(999)
else:
    print(7)
