using System;
using Cachly.Ben;

static class Smoke
{
    static void Check(bool ok, string what)
    {
        if (!ok) throw new Exception("FAILED: " + what);
    }

    static void Fill(Ben b)
    {
        b.Add(1, "Healing potion: restores health slowly over time");
        b.Add(2, "Healing potion recipe for the alchemist");
        b.Add(3, "Größe des Schwerts");
    }

    static void Main()
    {
        byte[] state;
        ulong wanted;
        using (var b = new Ben())
        {
            Fill(b);
            Check(b.Save().Length == 0, "nothing learned yet");
            Check(b.Rerank("GRÖSSE größe").Hits[0].Id == 3, "UTF-8");
            var r = b.Rerank("healing potion");
            Check(r.Hits.Length == 2, "both found");
            wanted = r.Hits[1].Id;
            Check(b.Feedback(r, wanted), "feedback");
            Check(b.Rerank("healing potion").Hits[0].Id == wanted, "learned");
            Check(b.Rerank("healing potion", new ulong[0]).Hits.Length == 0, "no candidates, no hits");
            Check(b.Rerank("healing potion", new ulong[] { 3 }).Hits.Length == 1, "given candidates");
            try { b.Feedback(r, wanted); Check(false, "a ranking counts once"); }
            catch (BenException e) { Check(e.Code == -5, "ticket"); }
            state = b.Save();
        }
        using (var b = new Ben())
        {
            Fill(b);
            b.Load(state);
            Check(b.Rerank("healing potion").Hits[0].Id == wanted, "state");
        }
        Console.WriteLine("C#: ok");
    }
}
