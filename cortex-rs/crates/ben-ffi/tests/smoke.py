from ben import Ben, BenError

with Ben() as b:
    b.add(1, "Healing potion: restores health slowly over time")
    b.add(2, "Healing potion recipe for the alchemist")
    r = b.rerank("healing potion")
    assert len(r) == 2
    wanted = r[1][0]
    assert b.feedback(r, [wanted])
    assert b.rerank("healing potion")[0][0] == wanted
    assert b.rerank("healing potion", candidates=[]) == []
    state = b.save()
    try:
        b.feedback(r, [wanted])
        raise AssertionError("a ranking counts once")
    except BenError as e:
        assert e.code == -5
with Ben() as c:
    assert c.save() == b""
    c.add(1, "Healing potion: restores health slowly over time")
    c.add(2, "Healing potion recipe for the alchemist")
    c.load(state)
    assert c.rerank("healing potion")[0][0] == wanted
print("Python: ok")
