# Module 2 - Python Internals & Visualization
I = []


def t(slug, title, summary, explanation, code, exercise, group="Execution model"):
    I.append(dict(slug=slug, title=title, group=group, summary=summary, explanation=explanation, syntax="",
                  code=code.strip("\n") + "\n", exercise=exercise, stdin=""))


t("variable-assignment", "Variable Assignment", "Assignment binds a name; it never copies.",
  "In `b = a`, Python makes `b` point at the same object as `a`. Nothing is copied. Rebinding `a` afterwards does not move `b`.",
  "a = 10\nb = a\na = 20\nprint(a, b)", "Predict the output before running.")
t("variable-references", "Variable References", "Two names can refer to one object.",
  "Names are labels attached to objects. When two names reference one list, a change made through either name is visible through both. The Memory tab shows both names pointing at one object card.",
  "x = [1, 2]\ny = x\ny.append(3)\nprint(x)\nprint(x is y)", "Make y a real copy using y = x[:] and compare.")
t("memory-representation", "Memory Representation", "Objects live in the heap; names live in frames.",
  "Small values like ints are shown inline, while containers are separate objects with an identity (#id). Each frame holds only names, and names hold references.",
  "name = \"Ada\"\nscores = [90, 85]\nprofile = {\"name\": name, \"scores\": scores}\nscores.append(70)\nprint(profile)", "Which object does profile['scores'] share with scores?")
t("mutable-vs-immutable", "Mutable vs Immutable Objects", "Lists change in place; tuples and strings cannot.",
  "Mutating a list keeps the same object. 'Changing' a string or int makes a new object and rebinds the name.",
  "s = \"cat\"\nt = s\ns = s + \"s\"\nprint(s, t)\nxs = [1]\nys = xs\nxs += [2]\nprint(xs, ys)", "Why did t stay 'cat' but ys changed?")
t("stack-and-heap", "Stack and Heap Concepts", "Frames on the stack, objects on the heap.",
  "Every call pushes a frame (with its local names) on the stack. Objects such as lists live in the heap and are shared by reference, so they survive after the frame is gone.",
  "def make():\n    data = [1, 2, 3]\n    return data\n\nresult = make()\nprint(result)", "Step to the return and note what remains after the frame disappears.")
t("function-call-stack", "Function Call Stack", "Each call gets its own frame.",
  "When `outer` calls `inner`, a new frame is pushed on top. When `inner` returns, it is popped and execution resumes in `outer`.",
  "def inner(x):\n    return x * 2\n\ndef outer(y):\n    z = inner(y) + 1\n    return z\n\nprint(outer(5))", "Draw the stack at the moment inner returns.")
t("local-and-global-scope", "Local and Global Scope", "Frames show which names are local.",
  "A function's locals live only in its frame. Global names live in the Global frame and are visible but not assignable without `global`.",
  "limit = 3\ndef check(n):\n    ok = n < limit\n    return ok\nprint(check(2), check(5))", "Add a global counter that counts calls.")
t("recursion-stack", "Recursion Stack", "Every recursive call is another frame.",
  "A recursive function stacks one frame per call until the base case returns, then the frames unwind one by one with their results.",
  "def fact(n):\n    if n <= 1:\n        return 1\n    return n * fact(n - 1)\n\nprint(fact(4))", "Watch the stack grow to depth 4, then unwind.")
t("object-references", "Object References", "Objects can contain references to other objects.",
  "A list of lists stores references to the inner lists. Appending the same inner list twice stores one object twice.",
  "row = [0, 0]\ngrid = [row, row]\ngrid[0][0] = 1\nprint(grid)", "Create a grid where rows are independent using a list comprehension.")
t("shallow-vs-deep-copy", "Shallow Copy vs Deep Copy", "A shallow copy shares nested objects.",
  "`copy.copy` duplicates the outer list only; inner lists are still shared. `copy.deepcopy` duplicates everything.",
  "import copy\na = [[1, 2], [3]]\nb = copy.copy(a)\nc = copy.deepcopy(a)\na[0].append(99)\nprint(b)\nprint(c)", "Which of b and c changed, and why?")
t("python-iterators", "Python Iterators", "An iterator hands out one item at a time.",
  "`iter()` gives an iterator and `next()` advances it. A `for` loop does exactly that until StopIteration.",
  "it = iter([\"a\", \"b\", \"c\"])\nprint(next(it))\nprint(next(it))\nprint(next(it))\nprint(next(it, \"done\"))", "Write a class with __iter__ and __next__ that counts down.")
t("generators", "Generators", "Functions that pause with yield.",
  "A generator function keeps its frame alive between values. Each `next()` resumes it right after the previous `yield`.",
  "def countdown(n):\n    while n > 0:\n        yield n\n        n -= 1\n\nfor v in countdown(3):\n    print(v)", "Write a generator for the first n squares.")
t("list-comprehensions", "List Comprehensions", "Build a list from a loop in one expression.",
  "`[expr for x in items if cond]` is a compact loop that builds a new list.",
  "nums = [1, 2, 3, 4, 5, 6]\nevens = [n * n for n in nums if n % 2 == 0]\nprint(evens)", "Make a dict of number to square with a dict comprehension.")
t("decorators", "Decorators", "Wrap a function to add behaviour.",
  "A decorator takes a function and returns another function. `@deco` above a def is shorthand for `f = deco(f)`.",
  "def logged(fn):\n    def wrapper(*args):\n        print(\"calling\", fn.__name__, args)\n        return fn(*args)\n    return wrapper\n\n@logged\ndef add(a, b):\n    return a + b\n\nprint(add(2, 3))", "Write a decorator that counts how many times a function was called.")
t("classes-and-objects", "Python Classes and Objects", "Each object holds its own attributes.",
  "Creating an object allocates a new heap object whose attributes are names pointing at values. Methods receive the object as `self`.",
  "class Point:\n    def __init__(self, x, y):\n        self.x = x\n        self.y = y\n\np = Point(1, 2)\nq = p\nq.x = 10\nprint(p.x)", "Why did p.x change when we only edited q?")
t("inheritance", "Inheritance", "A subclass reuses and extends a parent class.",
  "A subclass inherits attributes and methods. `super().__init__()` runs the parent's setup.",
  "class Animal:\n    def __init__(self, name):\n        self.name = name\n    def speak(self):\n        return \"...\"\n\nclass Dog(Animal):\n    def speak(self):\n        return self.name + \" says woof\"\n\nprint(Dog(\"Rex\").speak())", "Add a Cat class with its own speak.")
t("polymorphism", "Polymorphism", "Same call, different behaviour.",
  "Code that calls `shape.area()` works for any object that provides `area()`, whatever its class.",
  "class Square:\n    def __init__(self, s):\n        self.s = s\n    def area(self):\n        return self.s * self.s\n\nclass Circle:\n    def __init__(self, r):\n        self.r = r\n    def area(self):\n        return 3.14 * self.r * self.r\n\nfor shape in [Square(2), Circle(1)]:\n    print(shape.area())", "Add a Rectangle class.")
t("exception-propagation", "Exception Propagation", "Errors travel up the call stack.",
  "If a function does not handle an exception, it propagates to the caller, frame by frame, until something catches it.",
  "def c():\n    return 1 / 0\ndef b():\n    return c()\ndef a():\n    try:\n        return b()\n    except ZeroDivisionError:\n        return \"recovered\"\nprint(a())", "Remove the try and see which frames the traceback lists.")
