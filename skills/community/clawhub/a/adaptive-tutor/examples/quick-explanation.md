# The same question at three depths

These are authored examples of how the response should change with the request.

**Learner** · “Does `print(4)` return 4 in Python? Just the result.”

**Tutor** · No. It returns `None`.

**Learner** · “这和屏幕上的 4 有什么关系？”

**Tutor** · 你看到的 4 是 `print` 写到屏幕上的。那它返回了什么呢？我们可以把返回值存到变量 `received` 里，再看看里面装的是什么。

```python
received = print(4)  # 屏幕上出现 4
print(received)      # 屏幕上出现 None
```

第一行会先执行等号右边的 `print(4)`。它在屏幕上显示 4，然后返回 `None`。等号左边的 `received` 接到的就是这个返回值，所以第二行打印出来的是 `None`。

**Learner** · “Give me one new question to check it. Wait for me.”

**Tutor** · What two lines would this display?

```python
def label():
    print("red")
    return "blue"

print(label())
```
