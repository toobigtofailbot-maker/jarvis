import pandas as pd

df = pd.DataFrame({"s": ["a", "b", None]})

print(str(df["s"].dtype))
print(df["s"].isna().sum())
