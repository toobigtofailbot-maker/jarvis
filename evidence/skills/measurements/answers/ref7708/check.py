from envfile import load
cases={'PW="ab#cd"':{'PW':'ab#cd'},'PW = "ab#cd" # note':{'PW':'ab#cd'},'PW="ab" # say "x#y"':{'PW':'ab'},
'A=1 # c':{'A':'1'},'A=b#c':{'A':'b'},'# x="y#z"':{},'':{},'A=""':{'A':''},'A=it\'s # c':{'A':"it's"},'A="x"\nB="#"':{'A':'x','B':'#'}}
bad=0
for i,e in cases.items():
    try: g=load(i)
    except Exception as x: g=repr(x)
    if g!=e: bad+=1; print("FAIL",repr(i),g)
print(len(cases)-bad,"/",len(cases))
for i in ["PW='ab#cd'",'PW="a=b"','PW="a\\"#b"']:
    try: print(repr(i),load(i))
    except Exception as x: print(repr(i),repr(x))
