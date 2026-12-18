# Module 5 - original coding challenges. `tests` hold only the arguments; expected values are produced
# by running `ref` when the database is seeded, so tests can never disagree with the reference solution.
P = []


def p(slug, title, cat, diff, desc, func, starter, ref, tests, *, inp="", out="", cons="", hints=(), expl="",
      tc="", sc="", mode="plain", compare="exact", related=()):
    P.append(dict(slug=slug, title=title, category=cat, difficulty=diff, description=desc, func_name=func,
                  starter_code=starter, reference_solution=ref, tests=tests, input_format=inp, output_format=out,
                  constraints=cons, hints=list(hints), explanation=expl, time_complexity=tc, space_complexity=sc,
                  mode=mode, compare=compare, related=list(related)))


def S(sig, doc=""):
    return f"def {sig}:\n    # write your solution here\n    pass\n"


p("pair-sum-indices", "Pair Sum Indices", "Arrays and Hashing", "easy",
  "Given a list of integers `nums` and an integer `target`, return the indices `[i, j]` with `i < j` of the two numbers that add up to `target`. Exactly one such pair exists.",
  "pair_sum", S("pair_sum(nums, target)"),
  "def pair_sum(nums, target):\n    seen = {}\n    for i, v in enumerate(nums):\n        if target - v in seen:\n            return [seen[target - v], i]\n        seen[v] = i\n",
  [[[2, 7, 11, 15], 9], [[3, 2, 4], 6], [[3, 3], 6], [[-1, -2, -3, -4, -5], -8], [[1, 5, 9, 14, 20], 34]],
  inp="`nums`: list of integers, `target`: integer", out="A list of two indices", cons="2 <= len(nums) <= 10^4",
  hints=["Brute force checks every pair in O(n²).", "For each value, what number would complete the pair? Can a dictionary remember what you have seen?"],
  expl="Store each value's index in a dictionary as you scan. For each new value, check whether `target - value` was already seen.", tc="O(n)", sc="O(n)", related=["has-duplicate"])
p("has-duplicate", "Has Duplicate", "Arrays and Hashing", "easy",
  "Return `True` if any value appears at least twice in `nums`, otherwise `False`.", "has_duplicate", S("has_duplicate(nums)"),
  "def has_duplicate(nums):\n    return len(set(nums)) != len(nums)\n",
  [[[1, 2, 3, 1]], [[1, 2, 3, 4]], [[]], [[5]], [[7, 7, 7, 7]]], inp="`nums`: list of integers", out="A boolean", cons="0 <= len(nums) <= 10^5",
  hints=["A set holds each value at most once."], expl="Compare the size of the list with the size of its set.", tc="O(n)", sc="O(n)")
p("group-by-letters", "Group by Letters", "Arrays and Hashing", "medium",
  "Group the words that are made of the same letters (anagrams). Return a list of groups; order of groups and of words inside groups does not matter.",
  "group_words", S("group_words(words)"),
  "def group_words(words):\n    groups = {}\n    for w in words:\n        groups.setdefault(''.join(sorted(w)), []).append(w)\n    return list(groups.values())\n",
  [[["eat", "tea", "tan", "ate", "nat", "bat"]], [[""]], [["a"]], [["abc", "bca", "cab", "xyz"]]], compare="sorted2",
  inp="`words`: list of lowercase strings", out="List of lists of strings", hints=["Two anagrams have the same sorted letters. Use the sorted letters as a dictionary key."],
  expl="The sorted letters form a canonical key; words with the same key belong together.", tc="O(n·k log k)", sc="O(n·k)")
p("sorted-pair-sum", "Sorted Pair Sum", "Two Pointers", "easy",
  "`nums` is sorted in ascending order. Return the 0-based indices `[i, j]` (`i < j`) of two numbers that add up to `target`. Use O(1) extra space.",
  "sorted_pair_sum", S("sorted_pair_sum(nums, target)"),
  "def sorted_pair_sum(nums, target):\n    l, r = 0, len(nums) - 1\n    while l < r:\n        s = nums[l] + nums[r]\n        if s == target:\n            return [l, r]\n        if s < target:\n            l += 1\n        else:\n            r -= 1\n",
  [[[2, 7, 11, 15], 9], [[1, 2, 3, 4, 4], 8], [[-5, -2, 0, 3, 8], 1], [[1, 3], 4]],
  hints=["Start one pointer at each end. Which one should move when the sum is too small?"], expl="Moving the left pointer increases the sum; moving the right pointer decreases it.", tc="O(n)", sc="O(1)", related=["pair-sum-indices"])
p("most-water", "Most Water", "Two Pointers", "medium",
  "`heights[i]` is the height of a vertical wall at position `i`. Choose two walls so that, with the x-axis, they hold the most water. Return that area (width × the shorter height).",
  "most_water", S("most_water(heights)"),
  "def most_water(heights):\n    l, r, best = 0, len(heights) - 1, 0\n    while l < r:\n        best = max(best, (r - l) * min(heights[l], heights[r]))\n        if heights[l] < heights[r]:\n            l += 1\n        else:\n            r -= 1\n    return best\n",
  [[[1, 8, 6, 2, 5, 4, 8, 3, 7]], [[1, 1]], [[4, 3, 2, 1, 4]], [[1, 2, 1]], [[2, 3, 4, 5, 18, 17, 6]]],
  hints=["Width shrinks as the pointers move inwards, so only a taller wall can help.", "Move the pointer at the shorter wall."], expl="Always discard the shorter wall: keeping it can never produce a larger area with a narrower width.", tc="O(n)", sc="O(1)")
p("longest-unique-run", "Longest Unique Run", "Sliding Window", "medium",
  "Return the length of the longest substring of `s` that has no repeated characters.", "longest_unique", S("longest_unique(s)"),
  "def longest_unique(s):\n    last, start, best = {}, 0, 0\n    for i, ch in enumerate(s):\n        if ch in last and last[ch] >= start:\n            start = last[ch] + 1\n        last[ch] = i\n        best = max(best, i - start + 1)\n    return best\n",
  [["abcabcbb"], ["bbbbb"], ["pwwkew"], [""], ["abcdef"], ["dvdf"]],
  hints=["Keep a window [start, i]. When a repeat appears, where must start move to?"], expl="Remember the last index of each character; on a repeat inside the window, jump `start` past it.", tc="O(n)", sc="O(k)")
p("best-window-sum", "Best Window Sum", "Sliding Window", "easy",
  "Return the largest sum of any `k` consecutive items of `nums`.", "best_window", S("best_window(nums, k)"),
  "def best_window(nums, k):\n    cur = sum(nums[:k])\n    best = cur\n    for i in range(k, len(nums)):\n        cur += nums[i] - nums[i - k]\n        best = max(best, cur)\n    return best\n",
  [[[2, 1, 5, 1, 3, 2], 3], [[1, 4, 2, 10, 23, 3, 1, 0, 20], 4], [[5], 1], [[-1, -2, -3], 2]],
  hints=["Do not recompute the whole window: add the new item, remove the old one."], expl="Slide the window by one: add the entering value and subtract the leaving value.", tc="O(n)", sc="O(1)")
p("balanced-brackets", "Balanced Brackets", "Stack", "easy",
  "`s` contains only the characters `()[]{}`. Return `True` if every bracket is closed by the same kind in the correct order.", "is_balanced", S("is_balanced(s)"),
  "def is_balanced(s):\n    pair = {')': '(', ']': '[', '}': '{'}\n    stack = []\n    for ch in s:\n        if ch in pair:\n            if not stack or stack.pop() != pair[ch]:\n                return False\n        else:\n            stack.append(ch)\n    return not stack\n",
  [["()[]{}"], ["(]"], ["([{}])"], ["((("], [""], ["{[}]"]],
  hints=["Push openers; when you see a closer, the top of the stack must be its opener."], expl="A stack remembers the unclosed openers in order.", tc="O(n)", sc="O(n)")
p("warmer-days", "Warmer Days", "Stack", "medium",
  "For each day, return how many days you must wait for a warmer temperature, or `0` if none comes.", "warmer_days", S("warmer_days(temps)"),
  "def warmer_days(temps):\n    res, stack = [0] * len(temps), []\n    for i, t in enumerate(temps):\n        while stack and temps[stack[-1]] < t:\n            j = stack.pop()\n            res[j] = i - j\n        stack.append(i)\n    return res\n",
  [[[73, 74, 75, 71, 69, 72, 76, 73]], [[30, 40, 50, 60]], [[60, 50, 40]], [[70]]],
  hints=["Keep a stack of days still waiting for a warmer one."], expl="A monotonic stack of indexes: a warmer day pops and answers all colder days on the stack.", tc="O(n)", sc="O(n)")
p("insert-position", "Insert Position", "Binary Search", "easy",
  "`nums` is sorted and has no duplicates. Return the index of `target`, or the index where it would be inserted to keep the order.", "insert_position", S("insert_position(nums, target)"),
  "def insert_position(nums, target):\n    lo, hi = 0, len(nums)\n    while lo < hi:\n        mid = (lo + hi) // 2\n        if nums[mid] < target:\n            lo = mid + 1\n        else:\n            hi = mid\n    return lo\n",
  [[[1, 3, 5, 6], 5], [[1, 3, 5, 6], 2], [[1, 3, 5, 6], 7], [[1, 3, 5, 6], 0], [[], 4]],
  hints=["Use lo and hi, and halve the range each loop. Aim for O(log n)."], expl="Binary search for the first index whose value is >= target.", tc="O(log n)", sc="O(1)")
p("min-capacity", "Minimum Capacity", "Binary Search", "medium",
  "Packages with weights `weights` must be shipped in the given order within `days` days. Each day the ship carries consecutive packages up to its capacity. Return the smallest capacity that works.",
  "min_capacity", S("min_capacity(weights, days)"),
  "def min_capacity(weights, days):\n    lo, hi = max(weights), sum(weights)\n    while lo < hi:\n        mid = (lo + hi) // 2\n        need, cur = 1, 0\n        for w in weights:\n            if cur + w > mid:\n                need += 1\n                cur = 0\n            cur += w\n        if need <= days:\n            hi = mid\n        else:\n            lo = mid + 1\n    return lo\n",
  [[[1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 5], [[3, 2, 2, 4, 1, 4], 3], [[1, 2, 3, 1, 1], 4], [[7], 1]],
  hints=["The answer lies between max(weights) and sum(weights).", "Given a capacity, you can check in O(n) how many days are needed."], expl="Binary search on the capacity, with a greedy feasibility check.", tc="O(n log S)", sc="O(1)")
p("reverse-list", "Reverse a List", "Linked Lists", "easy",
  "Reverse a singly linked list and return the new head. Nodes have `.val` and `.next`. Tests give the list as a Python list.", "reverse_list",
  "class ListNode:\n    def __init__(self, val=0, next=None):\n        self.val = val\n        self.next = next\n\n\ndef reverse_list(head):\n    # write your solution here\n    pass\n",
  "def reverse_list(head):\n    prev = None\n    while head:\n        head.next, prev, head = prev, head, head.next\n    return prev\n",
  [[[1, 2, 3, 4, 5]], [[1, 2]], [[]], [[9]]], mode="linked_list",
  hints=["Keep prev and cur. Save cur.next before you overwrite it."], expl="Walk the list once and point each node back at its predecessor.", tc="O(n)", sc="O(1)")
p("tree-depth", "Tree Depth", "Trees", "easy",
  "Return the maximum depth (number of nodes on the longest root-to-leaf path) of a binary tree. Nodes have `.val`, `.left`, `.right`. Tests give the tree as a level-order list with `None` for missing nodes.",
  "tree_depth", "class TreeNode:\n    def __init__(self, val=0, left=None, right=None):\n        self.val = val\n        self.left = left\n        self.right = right\n\n\ndef tree_depth(root):\n    # write your solution here\n    pass\n",
  "def tree_depth(root):\n    if root is None:\n        return 0\n    return 1 + max(tree_depth(root.left), tree_depth(root.right))\n",
  [[[3, 9, 20, None, None, 15, 7]], [[1, None, 2]], [[]], [[1]]], mode="tree",
  hints=["The depth of a tree is 1 plus the larger depth of its two subtrees."], expl="Recurse into both children; an empty tree has depth 0.", tc="O(n)", sc="O(h)")
p("mirror-tree", "Mirror a Tree", "Trees", "easy",
  "Swap the left and right children of every node and return the root.", "mirror_tree",
  "class TreeNode:\n    def __init__(self, val=0, left=None, right=None):\n        self.val = val\n        self.left = left\n        self.right = right\n\n\ndef mirror_tree(root):\n    # write your solution here\n    pass\n",
  "def mirror_tree(root):\n    if root:\n        root.left, root.right = mirror_tree(root.right), mirror_tree(root.left)\n    return root\n",
  [[[4, 2, 7, 1, 3, 6, 9]], [[2, 1, 3]], [[]], [[1, 2]]], mode="tree",
  hints=["Mirror both subtrees, then swap them."], expl="Recursively mirror each child and swap them.", tc="O(n)", sc="O(h)", related=["tree-depth"])
p("prefix-counter", "Prefix Counter", "Tries", "medium",
  "For each string in `queries`, count how many strings in `words` start with it. Return the counts in order. A trie is a good fit.", "count_prefixes", S("count_prefixes(words, queries)"),
  "def count_prefixes(words, queries):\n    root = {}\n    for w in words:\n        node = root\n        for ch in w:\n            node = node.setdefault(ch, {'#': 0})\n            node['#'] += 1\n    out = []\n    for q in queries:\n        node = root\n        for ch in q:\n            node = node.get(ch)\n            if node is None:\n                break\n        out.append(node['#'] if node else 0)\n    return out\n",
  [[["apple", "app", "apt", "bat"], ["ap", "app", "b", "c"]], [["a"], ["a", "b"]], [[], ["x"]]],
  hints=["Store a counter at each trie node: how many words pass through it."], expl="Every trie node counts the words passing through it, so a query is just a walk of its length.", tc="O(total letters)", sc="O(total letters)")
p("kth-largest", "K-th Largest", "Heap / Priority Queue", "medium",
  "Return the k-th largest value in `nums` (counting duplicates).", "kth_largest", S("kth_largest(nums, k)"),
  "import heapq\n\n\ndef kth_largest(nums, k):\n    heap = []\n    for v in nums:\n        heapq.heappush(heap, v)\n        if len(heap) > k:\n            heapq.heappop(heap)\n    return heap[0]\n",
  [[[3, 2, 1, 5, 6, 4], 2], [[3, 2, 3, 1, 2, 4, 5, 5, 6], 4], [[1], 1], [[7, 7, 7], 3]],
  hints=["A min-heap of size k always holds the k largest values seen so far."], expl="Keep a min-heap of size k; its top is the k-th largest.", tc="O(n log k)", sc="O(k)")
p("all-subsets", "All Subsets", "Backtracking", "medium",
  "Return every subset of the distinct integers in `nums`, including the empty subset. Order does not matter.", "all_subsets", S("all_subsets(nums)"),
  "def all_subsets(nums):\n    res = [[]]\n    for v in nums:\n        res += [s + [v] for s in res]\n    return res\n",
  [[[1, 2, 3]], [[0]], [[]], [[4, 5]]], compare="sorted2",
  hints=["For each number you either take it or skip it."], expl="Each new value doubles the list: every existing subset, with and without it.", tc="O(n·2ⁿ)", sc="O(n·2ⁿ)")
p("count-islands", "Count Islands", "Graphs", "medium",
  "`grid` is a list of rows of `0` (water) and `1` (land). Count the islands: groups of land cells connected up, down, left or right.", "count_islands", S("count_islands(grid)"),
  "def count_islands(grid):\n    rows = len(grid)\n    cols = len(grid[0]) if rows else 0\n    seen = set()\n    def dfs(r, c):\n        if not (0 <= r < rows and 0 <= c < cols) or grid[r][c] != 1 or (r, c) in seen:\n            return\n        seen.add((r, c))\n        dfs(r + 1, c); dfs(r - 1, c); dfs(r, c + 1); dfs(r, c - 1)\n    n = 0\n    for r in range(rows):\n        for c in range(cols):\n            if grid[r][c] == 1 and (r, c) not in seen:\n                n += 1\n                dfs(r, c)\n    return n\n",
  [[[[1, 1, 0, 0], [1, 0, 0, 1], [0, 0, 1, 1]]], [[[1, 1], [1, 1]]], [[[0, 0], [0, 0]]], [[]], [[[1, 0, 1], [0, 1, 0], [1, 0, 1]]]],
  hints=["When you find unvisited land, flood-fill the whole island with DFS or BFS and count one."], expl="Each flood fill consumes exactly one island.", tc="O(m·n)", sc="O(m·n)")
p("stair-ways", "Stair Ways", "Dynamic Programming", "easy",
  "You can climb 1 or 2 steps at a time. In how many distinct ways can you climb `n` steps?", "stair_ways", S("stair_ways(n)"),
  "def stair_ways(n):\n    a, b = 1, 1\n    for _ in range(n - 1):\n        a, b = b, a + b\n    return b\n",
  [[1], [2], [3], [5], [10], [30]], hints=["The last move was a 1-step or a 2-step: ways(n) = ways(n-1) + ways(n-2)."], expl="It is the Fibonacci recurrence; keep only the last two values.", tc="O(n)", sc="O(1)")
p("fewest-coins", "Fewest Coins", "Dynamic Programming", "medium",
  "Given coin values `coins` (unlimited supply) and an `amount`, return the fewest coins that make the amount, or `-1` if impossible.", "fewest_coins", S("fewest_coins(coins, amount)"),
  "def fewest_coins(coins, amount):\n    INF = amount + 1\n    dp = [0] + [INF] * amount\n    for x in range(1, amount + 1):\n        for c in coins:\n            if c <= x:\n                dp[x] = min(dp[x], dp[x - c] + 1)\n    return dp[amount] if dp[amount] < INF else -1\n",
  [[[1, 2, 5], 11], [[2], 3], [[1], 0], [[1, 3, 4], 6], [[5, 10], 7]],
  hints=["Let dp[x] be the fewest coins for amount x. How does dp[x] relate to dp[x - coin]?"], expl="dp[x] = 1 + min(dp[x - c]) for each coin c <= x.", tc="O(n·amount)", sc="O(amount)")
p("edit-distance", "Edit Distance", "Dynamic Programming", "hard",
  "Return the minimum number of single-character insertions, deletions or replacements needed to turn string `a` into string `b`.", "edit_distance", S("edit_distance(a, b)"),
  "def edit_distance(a, b):\n    dp = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]\n    for i in range(len(a) + 1):\n        dp[i][0] = i\n    for j in range(len(b) + 1):\n        dp[0][j] = j\n    for i in range(1, len(a) + 1):\n        for j in range(1, len(b) + 1):\n            if a[i - 1] == b[j - 1]:\n                dp[i][j] = dp[i - 1][j - 1]\n            else:\n                dp[i][j] = 1 + min(dp[i - 1][j], dp[i][j - 1], dp[i - 1][j - 1])\n    return dp[-1][-1]\n",
  [["horse", "ros"], ["intention", "execution"], ["", "abc"], ["same", "same"], ["kitten", "sitting"]],
  hints=["dp[i][j] is the distance between the first i letters of a and the first j letters of b."], expl="If the last letters match, copy the diagonal; otherwise 1 plus the best of insert, delete or replace.", tc="O(mn)", sc="O(mn)", related=["fewest-coins"])
p("can-reach-end", "Can Reach the End", "Greedy", "medium",
  "`jumps[i]` is the farthest you can jump forward from index `i`. Starting at index 0, can you reach the last index?", "can_reach_end", S("can_reach_end(jumps)"),
  "def can_reach_end(jumps):\n    far = 0\n    for i, j in enumerate(jumps):\n        if i > far:\n            return False\n        far = max(far, i + j)\n    return True\n",
  [[[2, 3, 1, 1, 4]], [[3, 2, 1, 0, 4]], [[0]], [[1, 0, 1]], [[2, 0, 0]]],
  hints=["Track the farthest index reachable so far."], expl="If you ever stand beyond the farthest reachable index, you are stuck.", tc="O(n)", sc="O(1)")
p("merge-ranges", "Merge Ranges", "Intervals", "medium",
  "Given a list of `[start, end]` ranges, merge all overlapping ranges and return the result sorted by start.", "merge_ranges", S("merge_ranges(ranges)"),
  "def merge_ranges(ranges):\n    out = []\n    for s, e in sorted(ranges):\n        if out and s <= out[-1][1]:\n            out[-1][1] = max(out[-1][1], e)\n        else:\n            out.append([s, e])\n    return out\n",
  [[[[1, 3], [2, 6], [8, 10], [15, 18]]], [[[1, 4], [4, 5]]], [[[5, 6], [1, 2]]], [[]], [[[1, 10], [2, 3], [4, 5]]]],
  hints=["Sort by start. Then each range either overlaps the last merged range or starts a new one."], expl="After sorting, only the last merged range can overlap with the next one.", tc="O(n log n)", sc="O(n)")
p("lonely-number", "Lonely Number", "Bit Manipulation", "easy",
  "Every number in `nums` appears twice except one. Return the one that appears once. Use O(1) extra space.", "lonely_number", S("lonely_number(nums)"),
  "def lonely_number(nums):\n    x = 0\n    for v in nums:\n        x ^= v\n    return x\n",
  [[[2, 2, 1]], [[4, 1, 2, 1, 2]], [[7]], [[5, 3, 5]]], hints=["x ^ x == 0 and x ^ 0 == x."], expl="XOR cancels equal pairs, leaving the single value.", tc="O(n)", sc="O(1)")
p("rotate-square", "Rotate a Square", "Math and Geometry", "medium",
  "Return a new n×n matrix rotated 90 degrees clockwise.", "rotate_square", S("rotate_square(matrix)"),
  "def rotate_square(matrix):\n    return [list(row) for row in zip(*matrix[::-1])]\n",
  [[[[1, 2, 3], [4, 5, 6], [7, 8, 9]]], [[[1]]], [[[1, 2], [3, 4]]], [[[5, 1, 9, 11], [2, 4, 8, 10], [13, 3, 6, 7], [15, 14, 12, 16]]]],
  hints=["Reverse the rows, then transpose (zip(*rows))."], expl="Clockwise rotation equals reversing the row order and then transposing.", tc="O(n²)", sc="O(n²)")
p("trapped-water", "Trapped Water", "Two Pointers", "hard",
  "`heights[i]` is the height of a bar of width 1. After rain, how many units of water are trapped between the bars?", "trapped_water", S("trapped_water(heights)"),
  "def trapped_water(heights):\n    l, r = 0, len(heights) - 1\n    lmax = rmax = total = 0\n    while l < r:\n        if heights[l] < heights[r]:\n            lmax = max(lmax, heights[l])\n            total += lmax - heights[l]\n            l += 1\n        else:\n            rmax = max(rmax, heights[r])\n            total += rmax - heights[r]\n            r -= 1\n    return total\n",
  [[[0, 1, 0, 2, 1, 0, 1, 3, 2, 1, 2, 1]], [[4, 2, 0, 3, 2, 5]], [[]], [[3, 3]], [[5, 4, 1, 2]]],
  hints=["Water above a bar = min(tallest bar on its left, tallest on its right) - its height."], expl="Two pointers track the tallest bar seen from each side; move the side with the lower wall.", tc="O(n)", sc="O(1)", related=["most-water"])
