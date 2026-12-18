# Module 1 - Python Fundamentals. Tuple: (slug, title, group, summary, explanation, syntax, code, exercise[, stdin])
L = []


def t(slug, title, group, summary, explanation, syntax, code, exercise, stdin=""):
    L.append(dict(slug=slug, title=title, group=group, summary=summary, explanation=explanation,
                  syntax=syntax, code=code.strip("\n") + "\n", exercise=exercise, stdin=stdin))


t("introduction-to-python", "Introduction to Python", "Getting started",
  "What Python is and how a program runs, one line at a time.",
  "Python is an interpreted language: it reads your file from the top and executes each statement in order. The Visualizer below lets you watch that happen.\n\nPress **Run and visualize**, then step forward and watch the highlighted line move.",
  "print(value, ...)", 'print("Hello, Python!")\nprint("Python runs one line at a time.")',
  "Change the message and print your own name on a third line.")
t("python-syntax", "Python Syntax", "Getting started",
  "Indentation, comments and statements.",
  "Python groups code by indentation instead of braces. A line ending in a colon starts a block, and the block is indented by four spaces. Comments start with `#`.",
  "if condition:\n    statement  # indented block",
  "# A comment is ignored\nscore = 72\nif score >= 50:\n    print(\"pass\")\n    print(\"well done\")\nprint(\"finished\")",
  "Change score to 30. Which lines still run?")
t("variables", "Variables", "Core building blocks",
  "A variable is a name that points to a value.",
  "Assignment binds a name to a value. Reassigning moves the name to a new value; it does not change the old one. In the Memory tab, watch `y = x` make two names for the same value.",
  "name = expression", "x = 5\ny = x\nx = x + 1\nname = \"Ada\"\nprint(x, y, name)",
  "Create variables for your age and your city, then print them in one sentence.")
t("data-types", "Data Types", "Core building blocks",
  "int, float, str, bool, None and the type() function.",
  "Every value has a type. `type(value)` tells you which. Types decide what operations are allowed: you can add two numbers, but adding a number to a string is an error.",
  "type(value)", "a = 42\nb = 3.14\nc = \"text\"\nd = True\ne = None\nfor v in [a, b, c, d, e]:\n    print(v, type(v).__name__)",
  "Add a complex number such as 2+3j and print its type.")
t("type-conversion", "Type Conversion", "Core building blocks",
  "Convert between int, float, str and bool.",
  "`int()`, `float()`, `str()` and `bool()` create a new value of another type. A conversion that cannot work, such as `int('abc')`, raises ValueError.",
  "int(x)  float(x)  str(x)  bool(x)", "s = \"123\"\nn = int(s)\nf = float(n)\nback = str(f)\nprint(n + 1, f, back + \"!\")\nprint(bool(0), bool(\"\"), bool(\"a\"))",
  "Convert the string \"3.5\" to an int. What happens, and how can you fix it?")
t("input-and-output", "Input and Output", "Core building blocks",
  "Read with input(), write with print().",
  "`input()` returns text typed by the user. In this site, type the lines for input() into the **Input** tab of the console; a sample is already filled in.",
  "name = input(prompt)\nprint(a, b, sep=' ', end='\\n')",
  "name = input(\"Name? \")\nage = int(input(\"Age? \"))\nprint(\"Hello\", name)\nprint(\"Next year you will be\", age + 1)",
  "Ask for two numbers and print their sum.", stdin="Ada\n30")
t("operators", "Operators", "Core building blocks",
  "Arithmetic, comparison, logical and membership operators.",
  "`//` is floor division, `%` is the remainder and `**` is the power. Comparisons produce booleans, and `and`, `or`, `not` combine them.",
  "+ - * / // % **   == != < > <= >=   and or not   in",
  "a, b = 17, 5\nprint(a + b, a - b, a * b)\nprint(a / b, a // b, a % b, a ** 2)\nprint(a > b and b > 0, 5 in [1, 5, 9])",
  "Predict a // b and a % b for a = -17, b = 5, then run it.")
t("conditional-statements", "Conditional Statements", "Control flow",
  "Choose a path with if, elif and else.",
  "Python checks each condition from the top and runs the first block whose condition is true. `else` runs when none matched.",
  "if a:\n    ...\nelif b:\n    ...\nelse:\n    ...",
  "marks = 68\nif marks >= 90:\n    grade = \"A\"\nelif marks >= 75:\n    grade = \"B\"\nelif marks >= 60:\n    grade = \"C\"\nelse:\n    grade = \"F\"\nprint(grade)",
  "Add a grade D for marks from 50 to 59.")
t("for-loops", "For Loops", "Control flow",
  "Repeat code for each item of a sequence.",
  "A `for` loop takes the next item from an iterable and binds it to the loop variable, once per iteration. `range(n)` produces 0 to n-1.",
  "for item in iterable:\n    ...", "total = 0\nfor n in [10, 20, 30]:\n    total += n\n    print(n, total)\nfor i in range(3):\n    print(\"i =\", i)",
  "Use range(1, 6) to sum the numbers 1 to 5.")
t("while-loops", "While Loops", "Control flow",
  "Repeat while a condition stays true.",
  "A `while` loop re-checks its condition before each iteration. Something inside the loop must change the condition, or it never ends.",
  "while condition:\n    ...", "n = 27\nsteps = 0\nwhile n != 1:\n    n = n // 2 if n % 2 == 0 else 3 * n + 1\n    steps += 1\nprint(\"steps:\", steps)",
  "Count how many times you can halve 1000 before it drops below 1.")
t("nested-loops", "Nested Loops", "Control flow",
  "A loop inside a loop.",
  "For every iteration of the outer loop, the inner loop runs completely. Nested loops are how you walk a grid and why many algorithms are O(n²).",
  "for i in ...:\n    for j in ...:\n        ...", "for i in range(1, 4):\n    row = \"\"\n    for j in range(1, 4):\n        row += str(i * j) + \" \"\n    print(row)",
  "Print a right triangle of stars with 4 rows.")
t("break-and-continue", "Break and Continue", "Control flow",
  "Leave a loop early, or skip one iteration.",
  "`break` ends the loop immediately. `continue` jumps to the next iteration.",
  "break\ncontinue", "for n in range(1, 10):\n    if n % 2 == 0:\n        continue\n    if n > 7:\n        break\n    print(n)",
  "Find the first number above 50 that is divisible by 7 using break.")
t("strings", "Strings", "Text",
  "Immutable sequences of characters.",
  "Strings can be indexed and sliced. They are immutable: operations such as `upper()` return a new string and leave the original alone.",
  "s[i]  s[a:b]  len(s)", "s = \"visualize\"\nprint(s[0], s[-1], s[2:6], len(s))\nt = s.upper()\nprint(s, t)",
  "Print the string reversed using a slice.")
t("string-manipulation", "String Manipulation", "Text",
  "split, join, replace, strip and f-strings.",
  "`split` turns text into a list, `join` turns a list back into text. f-strings insert values with `{}`.",
  "s.split(sep)  sep.join(list)  s.replace(a, b)  f\"{x}\"", "line = \"  python is fun  \"\nwords = line.strip().split()\nprint(words)\nprint(\"-\".join(words))\nname = \"Ada\"\nprint(f\"{name} has {len(words)} words\")",
  "Count how many times the letter 'a' appears in a sentence.")
t("lists", "Lists", "Collections",
  "Ordered, mutable sequences.",
  "Lists hold items in order and can change in place. Two names pointing at one list see the same changes, which you can see in the Memory tab.",
  "xs = [..]  xs.append(v)  xs[i]  xs.pop()", "nums = [3, 1, 2]\nalias = nums\nnums.append(9)\nnums[0] = 7\nnums.sort()\nprint(nums, alias)",
  "Remove the largest number from the list.")
t("tuples", "Tuples", "Collections",
  "Immutable ordered sequences.",
  "A tuple cannot be changed after creation. Tuples are often used to return several values at once and to unpack them.",
  "t = (a, b)  x, y = t", "point = (3, 4)\nx, y = point\nprint(x, y)\ndef min_max(items):\n    return min(items), max(items)\nlo, hi = min_max([5, 2, 8])\nprint(lo, hi)",
  "Try point[0] = 9 and read the error message.")
t("sets", "Sets", "Collections",
  "Unordered collections of unique values.",
  "Sets drop duplicates and test membership fast. They support union `|`, intersection `&` and difference `-`.",
  "s = {1, 2}  s.add(x)  a | b  a & b", "a = {1, 2, 3, 3}\nb = {3, 4}\nprint(a, a | b, a & b, a - b)\nprint(2 in a)",
  "Remove duplicates from [1, 1, 2, 3, 3] using a set.")
t("dictionaries", "Dictionaries", "Collections",
  "Key to value mappings.",
  "A dictionary finds a value by its key in constant time on average. Keys must be hashable (strings, numbers, tuples).",
  "d = {k: v}  d[k]  d.get(k, default)", "counts = {}\nfor ch in \"banana\":\n    counts[ch] = counts.get(ch, 0) + 1\nprint(counts)\nfor k, v in counts.items():\n    print(k, v)",
  "Count word frequencies in a sentence.")
t("functions", "Functions", "Functions and scope",
  "Name a block of code and reuse it.",
  "Calling a function creates a new frame on the call stack with its own local variables. When it returns, the frame is removed. Step through to see the frame appear and disappear.",
  "def name(params):\n    ...\n    return value", "def area(w, h):\n    result = w * h\n    return result\n\na = area(3, 4)\nb = area(5, 6)\nprint(a, b)",
  "Write a function that returns the larger of two numbers.")
t("lambda-functions", "Lambda Functions", "Functions and scope",
  "Small anonymous functions.",
  "`lambda args: expression` creates a function without a name. It is handy as a key for `sorted`, `map` and `filter`.",
  "lambda x: expression", "square = lambda x: x * x\nwords = [\"pear\", \"fig\", \"banana\"]\nprint(square(6))\nprint(sorted(words, key=lambda w: len(w)))",
  "Sort a list of (name, age) tuples by age using a lambda.")
t("scope-of-variables", "Scope of Variables", "Functions and scope",
  "Local, global and the LEGB rule.",
  "Names are looked up in the Local, Enclosing, Global and Built-in scopes, in that order. Assigning inside a function creates a local variable unless declared `global`.",
  "global name", "count = 0\ndef bump():\n    global count\n    count += 1\ndef shadow():\n    count = 100\n    return count\nbump()\nprint(shadow(), count)",
  "Remove the global line. What error do you get?")
t("modules-and-packages", "Modules and Packages", "Functions and scope",
  "Reuse code with import.",
  "A module is a Python file; a package is a folder of modules. The standard library ships many modules such as `math`, `random` and `collections`.",
  "import module  from module import name", "import math\nfrom collections import Counter\nprint(math.sqrt(49), math.pi)\nprint(Counter(\"mississippi\"))",
  "Use math.gcd to find the greatest common divisor of 84 and 36.")
t("exception-handling", "Exception Handling", "Robust programs",
  "try, except, else and finally.",
  "When an error is raised, Python unwinds until it finds a matching `except`. `finally` always runs.",
  "try:\n    ...\nexcept ErrorType:\n    ...\nfinally:\n    ...", "def safe_div(a, b):\n    try:\n        return a / b\n    except ZeroDivisionError:\n        return None\n    finally:\n        print(\"checked\", a, b)\nprint(safe_div(6, 3))\nprint(safe_div(1, 0))",
  "Catch ValueError when converting \"x\" with int().")
t("file-handling", "File Handling", "Robust programs",
  "Read and write text files.",
  "`with open(...)` closes the file for you. In the browser, files live in a temporary in-memory file system that resets on reload.",
  "with open(path, mode) as f:", "with open(\"notes.txt\", \"w\") as f:\n    f.write(\"alpha\\nbeta\\ngamma\\n\")\nwith open(\"notes.txt\") as f:\n    lines = [line.strip() for line in f]\nprint(lines)",
  "Append a fourth line using mode \"a\" and read the file again.")
t("object-oriented-programming", "Object-Oriented Programming", "Robust programs",
  "Classes bundle data and behaviour.",
  "A class is a blueprint. `__init__` sets up each new object, and `self` refers to the object being used. Objects appear in the Memory tab with their attributes.",
  "class Name:\n    def __init__(self, ...):\n        ...", "class Account:\n    def __init__(self, owner, balance=0):\n        self.owner = owner\n        self.balance = balance\n    def deposit(self, amount):\n        self.balance += amount\n        return self.balance\n\nacc = Account(\"Ada\")\nacc.deposit(50)\nprint(acc.owner, acc.balance)",
  "Add a withdraw method that refuses to go below zero.")
