from phase5_optimization.optimizer import optimize_and_report

quads = [
    ("func", "main", 0, None),
    ("+", "3", "4", "t1"),
    ("=", "t1", None, "a"),
    ("*", "a", "2", "t2"),
    ("=", "t2", None, "b"),
    ("+", "3", "4", "t3"),
    ("=", "t3", None, "c"),
    ("+", "b", "c", "t4"),
    ("return", "t4", None, None),
    ("endfunc", "main", None, None),
]
before, after = optimize_and_report(quads)
print("BEFORE:", before)
print("AFTER :", after)