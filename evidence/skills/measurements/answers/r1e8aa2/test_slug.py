from articles import Articles

a = Articles()
got = [a.create(i, "News") for i in range(5)]
assert got == ["news", "news-2", "news-3", "news-4", "news-5"], got

b = Articles()
b.create(1, "News 2"); b.create(2, "News")
assert b.create(3, "News") == "news-3"
print("OK")
