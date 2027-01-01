from envfile import load, parse_line

assert parse_line('PASSWORD="ab#cd"') == ("PASSWORD", "ab#cd")
assert parse_line('PASSWORD = "ab#cd"  # note "x"') == ("PASSWORD", "ab#cd")
assert parse_line('A=b # c') == ("A", "b")
assert parse_line('A="b" # c') == ("A", "b")
assert parse_line('# X="a#b"') is None
assert parse_line('   ') is None
assert load('A=1\n#c\nB="#"') == {"A": "1", "B": "#"}
print("ok")
