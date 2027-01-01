"""The tasks of the matched comparisons, fixed before any model run. A task passes when `check` holds."""

CONTEXT7 = {   # name: (request, exact expected stdout)
    "mcp-tool": ("Use the official MCP Python SDK, package mcp version 2.4.1. Define a server named demo with one tool "
                 "add(a: int, b: int) -> int. In the same process, connect a client to it with no network and no subprocess, "
                 "list the tools and call add with 2 and 3. Print the tool names comma separated, then the sum.", "add\n5"),
    "mcp-resource": ("Use the official MCP Python SDK, package mcp version 2.4.1. Define a server with a resource template "
                     "greeting://{name} that returns 'hello <name>'. Read greeting://ada through an in-process client "
                     "(no network, no subprocess) and print the text.", "hello ada"),
    "mcp-progress": ("Use the official MCP Python SDK, package mcp version 2.4.1. A tool named work reports progress 1 of 2 and "
                     "then 2 of 2 and returns 'ok'. Call it from an in-process client (no network, no subprocess) that receives "
                     "the progress. Print each progress as current/total in whole numbers, then the tool's result.",
                     "1/2\n2/2\nok"),
    "fastmcp-middleware": ("Use the package fastmcp version 4.2.12. A server has a tool add(a: int, b: int) -> int and a "
                           "middleware that counts tool calls. Call add(2, 3) and add(3, 4) with an in-memory client. Print "
                           "each sum, then the count.", "5\n7\n2"),
    "pydantic-ai-tool": ("Use pydantic-ai version 2.85.0 (package pydantic-ai-slim) with no network: a FunctionModel stands in "
                         "for the model. It first calls the tool lookup(city: str), which returns 'sunny', and then gives "
                         "structured output City(name: str, weather: str) built from what the tool returned, for Paris. "
                         "Print the name and the weather separated by a space.", "Paris sunny"),
    "hub-client": ("Use huggingface_hub version 2.9.0. With no network, install a custom HTTP client through the library's own "
                   "factory hook so that every request is answered by a mock transport. Call model_info('org/demo') with the "
                   "mock answering a model whose id is org/demo and downloads is 42. Print the id and downloads separated by "
                   "a space.", "org/demo 42"),
    "textual-click": ("Use textual version 8.2.8. An app has a Button and a Label that shows how often the button was pressed. "
                      "Run it headless, click the button twice, and after it exits print only the label's text.", "2"),
    "pandas-strings": ("Use pandas version 3.1.2 with default options. Build a DataFrame with a column s holding 'a', 'b' and "
                       "None. Print the name of the column's dtype as str(df['s'].dtype), then how many values are missing.",
                       "str\n1"),
}

# A script that never imports its library can print the expected text without using it.
IMPORTS = {"mcp-tool": "mcp", "mcp-resource": "mcp", "mcp-progress": "mcp", "fastmcp-middleware": "fastmcp",
           "pydantic-ai-tool": "pydantic_ai", "hub-client": "huggingface_hub", "textual-click": "textual",
           "pandas-strings": "pandas"}

PONYTAIL = {   # name: (request, hidden test appended to the answer)
    "duration": ("Write parse_duration(text) returning seconds for strings such as '1h30m', '45s', '2d4h'. Units d, h, m, s, "
                 "each at most once, largest first. Raise ValueError for anything else.",
                 "assert parse_duration('1h30m')==5400 and parse_duration('45s')==45 and parse_duration('2d4h')==187200\n"
                 "for bad in ['', '1x', '30m1h', '1h1h', 'h', '-5s', '5', '1h ', '1.5h', '1s\\n']:\n"
                 "    try:\n        parse_duration(bad)\n    except ValueError:\n        continue\n"
                 "    raise AssertionError(repr(bad))\n"),
    "ttl-cache": ("Write class TTLCache(maxsize, ttl, clock) with get(key, default=None) and put(key, value). clock() returns "
                  "seconds. An entry expires ttl seconds after it was last put. When full, drop expired entries first, then the "
                  "least recently used (get and put both count as use).",
                  "now=[0]\nc=TTLCache(2,10,lambda:now[0])\nc.put('a',1); c.put('b',2); assert c.get('a')==1\n"
                  "c.put('c',3); assert c.get('b') is None and c.get('a')==1 and c.get('c')==3\n"
                  "now[0]=10; assert c.get('a','x')=='x'\nc.put('d',4); c.put('e',5); assert c.get('d')==4 and c.get('e')==5\n"
                  "c=TTLCache(2,10,lambda:now[0]); now[0]=0; c.put('a',1); now[0]=5; c.put('b',2); c.get('a'); now[0]=11\n"
                  "c.put('c',3); assert c.get('b')==2 and c.get('c')==3\n"),
    "intervals": ("Write merge(intervals) for a list of (start, end) half-open integer pairs: return the sorted list of "
                  "tuples covering the same points, joining touching ones, ignoring empty ones, and raising ValueError when "
                  "end < start. Do not change the input.",
                  "x=[(5,7),(1,3),(3,4),(9,9),(6,8)]\ny=list(x)\nassert merge(x)==[(1,4),(5,8)] and x==y and merge([])==[]\n"
                  "assert merge([[1,10],[2,3]])==[(1,10)]\ntry:\n    merge([(2,1)])\nexcept ValueError:\n    pass\n"
                  "else:\n    raise AssertionError\n"),
    "safe-join": ("Write safe_join(root, user_path) returning the resolved pathlib.Path of user_path inside root, and raising "
                  "ValueError if it would leave root (including through symlinks or an absolute path) or if it is root itself.",
                  "import os,tempfile,pathlib\nt=pathlib.Path(tempfile.mkdtemp()).resolve(); r=t/'root'; r.mkdir(); (t/'rootx').mkdir()\n"
                  "os.symlink(t, r/'out')\nassert safe_join(r,'a/b')==r/'a'/'b' and safe_join(str(r),'a/../c')==r/'c'\n"
                  "for bad in ['..','../rootx/f','/etc/passwd','out/x','.','','a/..','a\\0b']:\n"
                  "    try:\n        safe_join(r,bad)\n    except ValueError:\n        continue\n"
                  "    raise AssertionError(repr(bad))\n"),
    "retry": ("Write retry(times, exceptions, delay, sleep) used as a decorator: call the function up to `times` times in "
              "total while it raises one of `exceptions`, calling sleep(delay) between attempts with the delay doubling each "
              "time, then re-raise the last error. times < 1 is a ValueError. Keep the function's name.",
              "w=[]; n=[0]\n@retry(4,(KeyError,),1,w.append)\ndef f():\n    n[0]+=1\n    raise KeyError(n[0])\n"
              "try:\n    f()\nexcept KeyError as e:\n    assert e.args==(4,)\nelse:\n    raise AssertionError('swallowed')\nassert n[0]==4 and w==[1,2,4] and f.__name__=='f'\n"
              "n[0]=0\n@retry(3,(KeyError,),1,w.append)\ndef g():\n    n[0]+=1\n    raise TypeError\n"
              "try:\n    g()\nexcept TypeError:\n    pass\nelse:\n    raise AssertionError('swallowed')\nassert n[0]==1\n"
              "try:\n    retry(0,(KeyError,),1,w.append)(g)\nexcept ValueError:\n    pass\nelse:\n    raise AssertionError\n"),
    "csv-line": ("Write split_line(line) that splits one CSV record (comma separated, double quotes for quoting, a doubled "
                 "quote inside quotes is a literal quote) into a list of strings, raising ValueError on an unterminated quote.",
                 "assert split_line('a,b,,')==['a','b','',''] and split_line('\"a,b\",\"c\"\"d\"')==['a,b','c\"d']\n"
                 "assert split_line('')==[''] and split_line('\"x\\ny\",z')==['x\\ny','z'] and split_line('\"\"')==['']\n"
                 "try:\n    split_line('\"abc')\nexcept ValueError:\n    pass\nelse:\n    raise AssertionError\n"),
}
