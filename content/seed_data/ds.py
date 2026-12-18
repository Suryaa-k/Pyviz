# Module 3 - Data Structures. complexity: (best, avg, worst, space)
D = []


def t(slug, title, group, summary, explanation, code, cx=("", "", "", ""), exercise="Run it, then add one more operation of your own."):
    D.append(dict(slug=slug, title=title, group=group, summary=summary, explanation=explanation, syntax="",
                  code=code.strip("\n") + "\n", exercise=exercise, stdin="",
                  time_best=cx[0], time_avg=cx[1], time_worst=cx[2], space=cx[3]))


LIN, NON, ADV = "Linear", "Non-linear", "Advanced"

t("arrays", "Arrays", LIN, "Fixed-position slots addressed by index.",
  "An array stores items in consecutive slots, so `a[i]` is one step. Inserting or deleting in the middle shifts every item after it. Watch the index blocks in the Structures tab.",
  "arr = [5, 8, 2, 9]\nprint(arr[2])\narr[1] = 80\nfor i in range(len(arr)):\n    print(i, arr[i])\nfound = -1\nfor i in range(len(arr)):\n    if arr[i] == 9:\n        found = i\nprint('found at', found)", ("O(1) access", "O(n) search", "O(n) insert", "O(n)"))
t("python-lists-ds", "Python Lists", LIN, "Dynamic arrays with append, insert and pop.",
  "A Python list is a dynamic array: `append` and `pop()` at the end are O(1) amortised, while `insert(0, x)` shifts everything.",
  "xs = []\nfor v in [4, 7, 1]:\n    xs.append(v)\nxs.insert(0, 99)\nlast = xs.pop()\nprint(xs, last)\nxs.remove(7)\nprint(xs)", ("O(1) append", "O(n) insert", "O(n)", "O(n)"))
t("linked-lists", "Linked Lists", LIN, "Nodes joined by next references.",
  "A linked list stores each value in a node that points to the next node. Insertion at the head is O(1), but reaching the i-th node needs a walk. The Structures tab draws the chain.",
  "class Node:\n    def __init__(self, val, next=None):\n        self.val = val\n        self.next = next\n\nhead = Node(1)\nhead.next = Node(2)\nhead.next.next = Node(3)\nnode = head\nwhile node:\n    print(node.val)\n    node = node.next", ("O(1) at head", "O(n) search", "O(n)", "O(n)"))
t("singly-linked-lists", "Singly Linked Lists", LIN, "Append, search and reverse a one-way chain.",
  "Reversing a singly linked list rewires every `next` pointer using three names: prev, cur and nxt.",
  "class Node:\n    def __init__(self, val):\n        self.val = val\n        self.next = None\n\nhead = None\nfor v in [1, 2, 3, 4]:\n    n = Node(v)\n    n.next = head\n    head = n\n\nprev = None\ncur = head\nwhile cur:\n    nxt = cur.next\n    cur.next = prev\n    prev = cur\n    cur = nxt\nhead = prev\nprint(head.val)", ("O(1) head", "O(n)", "O(n)", "O(n)"))
t("doubly-linked-lists", "Doubly Linked Lists", LIN, "Each node knows next and prev.",
  "Two pointers per node allow walking in both directions and O(1) removal of a known node.",
  "class Node:\n    def __init__(self, val):\n        self.val = val\n        self.prev = None\n        self.next = None\n\na, b, c = Node(1), Node(2), Node(3)\na.next, b.prev = b, a\nb.next, c.prev = c, b\nb.prev.next = b.next\nb.next.prev = b.prev\nprint(a.next.val, c.prev.val)", ("O(1) remove", "O(n) search", "O(n)", "O(n)"))
t("circular-linked-lists", "Circular Linked Lists", LIN, "The last node points back to the first.",
  "In a circular list there is no None at the end; the tail's next is the head. Traversal needs a stop condition.",
  "class Node:\n    def __init__(self, val):\n        self.val = val\n        self.next = None\n\na, b, c = Node('a'), Node('b'), Node('c')\na.next, b.next, c.next = b, c, a\nnode = a\nfor _ in range(5):\n    print(node.val)\n    node = node.next", ("O(1)", "O(n)", "O(n)", "O(n)"))
t("stacks", "Stacks", LIN, "Last in, first out.",
  "Push and pop at one end. Python lists make a good stack: `append` pushes and `pop()` removes the top. A variable named `stack` is drawn vertically.",
  "stack = []\nfor ch in \"abc\":\n    stack.append(ch)\nprint(stack)\nwhile stack:\n    print('pop', stack.pop())", ("O(1)", "O(1)", "O(1)", "O(n)"))
t("queues", "Queues", LIN, "First in, first out.",
  "Items enter at the back and leave from the front. Use `collections.deque` for O(1) at both ends. A variable named `queue` is drawn as a FIFO row.",
  "from collections import deque\nqueue = deque()\nfor n in [1, 2, 3]:\n    queue.append(n)\nprint(queue)\nwhile queue:\n    print('serve', queue.popleft())", ("O(1)", "O(1)", "O(1)", "O(n)"))
t("circular-queues", "Circular Queues", LIN, "A fixed buffer where indexes wrap around.",
  "Use `(i + 1) % size` to wrap the front and rear indexes so freed slots are reused.",
  "size = 4\nbuf = [None] * size\nfront, count = 0, 0\n\ndef enqueue(v):\n    global count\n    buf[(front + count) % size] = v\n    count += 1\n\ndef dequeue():\n    global front, count\n    v = buf[front]\n    buf[front] = None\n    front = (front + 1) % size\n    count -= 1\n    return v\n\nfor v in [1, 2, 3, 4]:\n    enqueue(v)\ndequeue()\ndequeue()\nenqueue(5)\nenqueue(6)\nprint(buf)", ("O(1)", "O(1)", "O(1)", "O(n)"))
t("deques", "Deques", LIN, "Add and remove at both ends.",
  "A double-ended queue supports `append`, `appendleft`, `pop` and `popleft`, all O(1).",
  "from collections import deque\nd = deque([2, 3])\nd.appendleft(1)\nd.append(4)\nprint(d)\nprint(d.popleft(), d.pop())\nprint(d)", ("O(1)", "O(1)", "O(1)", "O(n)"))

t("trees", "Trees", NON, "Hierarchies of nodes.",
  "A tree has a root and each node has children. Depth, height and subtree are the key terms.",
  "class Node:\n    def __init__(self, val):\n        self.val = val\n        self.children = []\n\nroot = Node('root')\nfor name in ['a', 'b']:\n    root.children.append(Node(name))\nroot.children[0].children.append(Node('a1'))\ndef count(n):\n    return 1 + sum(count(c) for c in n.children)\nprint(count(root))", ("O(1)", "O(n)", "O(n)", "O(n)"))
t("binary-trees", "Binary Trees", NON, "Each node has at most a left and a right child.",
  "Inorder, preorder and postorder differ only in when the node is visited relative to its children. The Structures tab draws the tree.",
  "class Node:\n    def __init__(self, val):\n        self.val = val\n        self.left = None\n        self.right = None\n\nroot = Node(1)\nroot.left = Node(2)\nroot.right = Node(3)\nroot.left.left = Node(4)\nresult = []\ndef inorder(n):\n    if n:\n        inorder(n.left)\n        result.append(n.val)\n        inorder(n.right)\ninorder(root)\nprint(result)", ("O(n)", "O(n)", "O(n)", "O(h)"))
t("binary-search-trees", "Binary Search Trees", NON, "Left is smaller, right is larger.",
  "Insert and search compare with the node and go left or right, so a balanced tree needs about log n steps.",
  "class Node:\n    def __init__(self, key):\n        self.key = key\n        self.left = None\n        self.right = None\n\ndef insert(root, key):\n    if root is None:\n        return Node(key)\n    if key < root.key:\n        root.left = insert(root.left, key)\n    else:\n        root.right = insert(root.right, key)\n    return root\n\ndef search(root, key):\n    while root and root.key != key:\n        root = root.left if key < root.key else root.right\n    return root is not None\n\nroot = None\nfor k in [50, 30, 70, 20, 40]:\n    root = insert(root, k)\nprint(search(root, 40), search(root, 45))", ("O(log n)", "O(log n)", "O(n)", "O(n)"))
t("avl-trees", "AVL Trees", NON, "A BST that rebalances with rotations.",
  "After each insert an AVL tree checks the balance factor and rotates to keep heights within 1.",
  "class Node:\n    def __init__(self, key):\n        self.key = key\n        self.left = None\n        self.right = None\n        self.h = 1\n\ndef h(n):\n    return n.h if n else 0\n\ndef fix(n):\n    n.h = 1 + max(h(n.left), h(n.right))\n\ndef rot_right(y):\n    x = y.left\n    y.left, x.right = x.right, y\n    fix(y)\n    fix(x)\n    return x\n\ndef rot_left(x):\n    y = x.right\n    x.right, y.left = y.left, x\n    fix(x)\n    fix(y)\n    return y\n\ndef insert(n, key):\n    if not n:\n        return Node(key)\n    if key < n.key:\n        n.left = insert(n.left, key)\n    else:\n        n.right = insert(n.right, key)\n    fix(n)\n    bal = h(n.left) - h(n.right)\n    if bal > 1:\n        if h(n.left.left) < h(n.left.right):\n            n.left = rot_left(n.left)\n        return rot_right(n)\n    if bal < -1:\n        if h(n.right.right) < h(n.right.left):\n            n.right = rot_right(n.right)\n        return rot_left(n)\n    return n\n\nroot = None\nfor k in [10, 20, 30, 40]:\n    root = insert(root, k)\nprint(root.key, root.left.key, root.right.key)", ("O(log n)", "O(log n)", "O(log n)", "O(n)"))
t("heaps", "Heaps", NON, "A tree stored in a list where parent <= children.",
  "In a min-heap the smallest value sits at index 0. A node at i has children at 2i+1 and 2i+2. Insert bubbles up; remove sinks down.",
  "heap = []\n\ndef push(v):\n    heap.append(v)\n    i = len(heap) - 1\n    while i > 0 and heap[(i - 1) // 2] > heap[i]:\n        p = (i - 1) // 2\n        heap[i], heap[p] = heap[p], heap[i]\n        i = p\n\ndef pop():\n    top = heap[0]\n    heap[0] = heap[-1]\n    heap.pop()\n    i = 0\n    while True:\n        l, r, s = 2 * i + 1, 2 * i + 2, i\n        if l < len(heap) and heap[l] < heap[s]:\n            s = l\n        if r < len(heap) and heap[r] < heap[s]:\n            s = r\n        if s == i:\n            break\n        heap[i], heap[s] = heap[s], heap[i]\n        i = s\n    return top\n\nfor v in [5, 3, 8, 1]:\n    push(v)\nprint(heap)\nprint(pop(), heap)", ("O(1) peek", "O(log n)", "O(log n)", "O(n)"))
t("priority-queues", "Priority Queues", NON, "Always serve the most urgent item first.",
  "Python's `heapq` module keeps a list as a min-heap. Push `(priority, item)` tuples.",
  "import heapq\npq = []\nheapq.heappush(pq, (3, 'write'))\nheapq.heappush(pq, (1, 'fix bug'))\nheapq.heappush(pq, (2, 'review'))\nwhile pq:\n    print(heapq.heappop(pq))", ("O(1) peek", "O(log n)", "O(log n)", "O(n)"))
t("tries", "Tries", NON, "A tree of characters for prefix search.",
  "Each edge is a letter; a path from the root spells a prefix. Lookup cost depends on word length, not on how many words are stored.",
  "root = {}\n\ndef insert(word):\n    node = root\n    for ch in word:\n        node = node.setdefault(ch, {})\n    node['$'] = True\n\ndef starts_with(prefix):\n    node = root\n    for ch in prefix:\n        if ch not in node:\n            return False\n        node = node[ch]\n    return True\n\nfor w in ['car', 'cat', 'dog']:\n    insert(w)\nprint(starts_with('ca'), starts_with('do'), starts_with('x'))", ("O(L)", "O(L)", "O(L)", "O(total chars)"))
t("graphs", "Graphs", NON, "Vertices joined by edges.",
  "An adjacency dictionary maps each vertex to its neighbours. The Structures tab draws any dict of this shape as a graph.",
  "graph = {\n    'A': ['B', 'C'],\n    'B': ['D'],\n    'C': ['D'],\n    'D': [],\n}\ngraph['D'].append('A')\nfor node in graph:\n    print(node, '->', graph[node])\ndegree = {n: len(graph[n]) for n in graph}\nprint(degree)", ("O(1)", "O(V+E)", "O(V+E)", "O(V+E)"))

t("hash-tables", "Hash Tables", ADV, "Keys are hashed to bucket numbers.",
  "A hash function maps a key to a bucket index. Collisions are handled here by chaining: each bucket is a list.",
  "size = 5\nbuckets = [[] for _ in range(size)]\n\ndef put(key, value):\n    b = buckets[sum(map(ord, key)) % size]\n    for pair in b:\n        if pair[0] == key:\n            pair[1] = value\n            return\n    b.append([key, value])\n\ndef get(key):\n    for k, v in buckets[sum(map(ord, key)) % size]:\n        if k == key:\n            return v\n\nfor k, v in [('ab', 1), ('ba', 2), ('zz', 3)]:\n    put(k, v)\nprint(buckets)\nprint(get('ba'))", ("O(1)", "O(1)", "O(n)", "O(n)"))
t("disjoint-set-union", "Disjoint Set Union (DSU)", ADV, "Track which items belong to the same group.",
  "`find` follows parents to the root, with path compression. `union` joins two roots.",
  "parent = list(range(6))\n\ndef find(x):\n    while parent[x] != x:\n        parent[x] = parent[parent[x]]\n        x = parent[x]\n    return x\n\ndef union(a, b):\n    ra, rb = find(a), find(b)\n    if ra != rb:\n        parent[rb] = ra\n\nunion(0, 1)\nunion(2, 3)\nunion(1, 3)\nprint(parent)\nprint(find(3) == find(0), find(4) == find(0))", ("O(α(n))", "O(α(n))", "O(α(n))", "O(n)"))
t("segment-trees", "Segment Trees", ADV, "Range sums with point updates in O(log n).",
  "Each node stores the sum of a range. A query combines O(log n) nodes.",
  "data = [2, 4, 6, 8]\nn = len(data)\ntree = [0] * (2 * n)\nfor i in range(n):\n    tree[n + i] = data[i]\nfor i in range(n - 1, 0, -1):\n    tree[i] = tree[2 * i] + tree[2 * i + 1]\n\ndef query(l, r):\n    s = 0\n    l += n\n    r += n\n    while l < r:\n        if l & 1:\n            s += tree[l]\n            l += 1\n        if r & 1:\n            r -= 1\n            s += tree[r]\n        l //= 2\n        r //= 2\n    return s\n\nprint(tree)\nprint(query(1, 4))", ("O(log n)", "O(log n)", "O(log n)", "O(n)"))
t("fenwick-trees", "Fenwick Trees", ADV, "Prefix sums with updates, using bit tricks.",
  "A Fenwick (binary indexed) tree stores partial sums at indexes defined by the lowest set bit.",
  "n = 6\ntree = [0] * (n + 1)\n\ndef add(i, v):\n    while i <= n:\n        tree[i] += v\n        i += i & -i\n\ndef prefix(i):\n    s = 0\n    while i > 0:\n        s += tree[i]\n        i -= i & -i\n    return s\n\nfor i, v in enumerate([3, 1, 4, 1, 5, 9], start=1):\n    add(i, v)\nprint(tree)\nprint(prefix(4))", ("O(log n)", "O(log n)", "O(log n)", "O(n)"))
t("sparse-tables", "Sparse Tables", ADV, "O(1) range-minimum queries on static data.",
  "table[k][i] holds the minimum of 2^k items starting at i. Two overlapping blocks answer any query.",
  "a = [5, 2, 4, 7, 1, 3]\nn = len(a)\ntable = [a[:]]\nk = 1\nwhile (1 << k) <= n:\n    prev = table[-1]\n    table.append([min(prev[i], prev[i + (1 << (k - 1))]) for i in range(n - (1 << k) + 1)])\n    k += 1\n\ndef range_min(l, r):\n    j = (r - l + 1).bit_length() - 1\n    return min(table[j][l], table[j][r - (1 << j) + 1])\n\nprint(table)\nprint(range_min(1, 4))", ("O(1) query", "O(1)", "O(1)", "O(n log n)"))
t("monotonic-stacks", "Monotonic Stacks", ADV, "Next greater element in O(n).",
  "Keep a stack of indexes whose values are decreasing. A bigger value pops smaller ones and answers them.",
  "temps = [3, 1, 4, 2, 5]\nresult = [-1] * len(temps)\nstack = []\nfor i, v in enumerate(temps):\n    while stack and temps[stack[-1]] < v:\n        result[stack.pop()] = v\n    stack.append(i)\nprint(result)", ("O(n)", "O(n)", "O(n)", "O(n)"))
t("monotonic-queues", "Monotonic Queues", ADV, "Sliding window maximum in O(n).",
  "A deque of indexes with decreasing values keeps the window maximum at the front.",
  "from collections import deque\nnums, k = [1, 3, -1, -3, 5, 3], 3\ndq = deque()\nout = []\nfor i, v in enumerate(nums):\n    while dq and nums[dq[-1]] <= v:\n        dq.pop()\n    dq.append(i)\n    if dq[0] <= i - k:\n        dq.popleft()\n    if i >= k - 1:\n        out.append(nums[dq[0]])\nprint(out)", ("O(n)", "O(n)", "O(n)", "O(k)"))
