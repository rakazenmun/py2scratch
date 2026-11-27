scores = {1: 10, 2: 20, 1: 30}
alias = scores
alias[3] = [40, 50]
alias[2] = 25
print(len(scores))
print(scores[1])
print(scores[2])
print(scores[3][-1])
