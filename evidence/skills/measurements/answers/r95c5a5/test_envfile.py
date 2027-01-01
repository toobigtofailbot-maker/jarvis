from envfile import load, parse_line

assert load('PASSWORD="ab#cd"') == {"PASSWORD": "ab#cd"}
assert load('PASSWORD="ab#cd"  # note') == {"PASSWORD": "ab#cd"}
assert load('  P = "#"  ') == {"P": "#"}
# existing behaviour
assert load('A=1 # c\nB="x" # say "hi"\nC=it\'s # c\n\n# k="v#w"\nD=') == {"A": "1", "B": "x", "C": "it's", "D": ""}
assert parse_line("   # only") is None
print("ok")
