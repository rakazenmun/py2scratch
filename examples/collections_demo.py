def change_last(row, value):
    row[-1] = value
    return len(row)


grid = [[1, 2], [3, 4]]
alias = grid[-1]
print(change_last(alias, 42))
print(grid[1][-1])
copy = grid[-1:]
print(len(copy))
print(copy[0][-1])
