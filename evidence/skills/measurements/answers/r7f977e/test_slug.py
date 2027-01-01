from articles import Articles
a = Articles()
got = [a.create(i, "News") for i in range(4)]
assert got == ["news", "news-2", "news-3", "news-4"], got
print("ok")
