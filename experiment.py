from app import train, samples, investigate, evaluate
model = train(list(samples(17,1000)))
rows = list(samples(29,200))
print('Minimum failures | Method | TP FP FN TN | Precision Recall F1 (%)')
for limit in [3,4,5,6]:
    cases = [investigate(row,model,threshold=limit) for row in rows]
    print(limit, *evaluate(rows,cases)[-1])
