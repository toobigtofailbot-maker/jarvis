# /// script
# dependencies = ["pandas==3.1.2"]
# ///

import pandas as pd

df = pd.DataFrame({'s': ['a', 'b', None]})
print(str(df['s'].dtype))
print(df['s'].isna().sum())
