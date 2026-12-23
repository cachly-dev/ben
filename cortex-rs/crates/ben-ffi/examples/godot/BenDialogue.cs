// Godot 4 (.NET build): picks the line an NPC answers with and learns from what the player does with it.
// Needs examples/csharp/Ben.cs and the native library, see ../../README.md.
using System;
using Cachly.Ben;
using Godot;

public partial class BenDialogue : Node
{
    const string SavePath = "user://ben.state";

    [Export(PropertyHint.MultilineText)] public string[] Lines = Array.Empty<string>();

    Ben ben;
    Ranking last;

    public override void _Ready()
    {
        ben = new Ben();
        for (int i = 0; i < Lines.Length; i++) ben.Add((ulong)i, Lines[i]);
        if (!FileAccess.FileExists(SavePath)) return;
        try { ben.Load(FileAccess.GetFileAsBytes(SavePath)); }
        catch (BenException e) { GD.PushWarning("Ben starts fresh, the save is unreadable: " + e.Message); }
    }

    /// <summary>Up to three lines that fit, best first. Also callable from GDScript.</summary>
    public string[] Ask(string playerSays)
    {
        last = ben.Rerank(playerSays, k: 3);
        return Array.ConvertAll(last.Hits, h => Lines[h.Id]);
    }

    /// <summary>Call this when the player picks one of the lines of the last Ask.</summary>
    public void Chosen(int index)
    {
        // With a single line there is nothing to compare, so nothing to learn. A ranking counts once.
        if (last == null || last.Hits.Length < 2) return;
        ben.Feedback(last, last.Hits[index].Id);
        last = null;
    }

    public override void _ExitTree()
    {
        if (ben == null) return;
        byte[] state = ben.Save();
        if (state.Length > 0)
        {
            using var file = FileAccess.Open(SavePath, FileAccess.ModeFlags.Write);
            file?.StoreBuffer(state);
        }
        ben.Dispose();
        ben = null;
    }
}
