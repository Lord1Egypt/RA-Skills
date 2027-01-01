# Follow the state before editing code

**Learner** · “Help me understand why these two lists change together. Ask me to predict first.”

```python
a = ["map"]
b = a
b.append("pen")
print(a)
```

**Tutor** · After the append, what do you expect the last line to print?

**Learner** · “I think just map.”

**Tutor** · The expected output is `['map', 'pen']`. Assignment gives the same list a second name.

| After | What a refers to | What b refers to |
| --- | --- | --- |
| First line | List 1 containing map | No binding yet |
| Assignment | List 1 | List 1 |
| Append | List 1 containing map and pen | The same List 1 |

To compare, replace only the second line with `b = a.copy()`. Now the outer lists are distinct. Predict what the last line prints in that version.
