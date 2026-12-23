// Unity: picks the line an NPC answers with and learns from what the player does with it.
// Needs examples/csharp/Ben.cs and the native library, see ../../README.md.
using System.IO;
using Cachly.Ben;
using UnityEngine;

public sealed class BenDialogue : MonoBehaviour
{
    [SerializeField, TextArea] string[] lines;

    Ben ben;
    Ranking last;

    string SavePath => Path.Combine(Application.persistentDataPath, "ben.state");

    void Awake()
    {
        ben = new Ben();
        for (int i = 0; i < lines.Length; i++) ben.Add((ulong)i, lines[i]);
        if (!File.Exists(SavePath)) return;
        try { ben.Load(File.ReadAllBytes(SavePath)); }
        catch (BenException e) { Debug.LogWarning("Ben starts fresh, the save is unreadable: " + e.Message); }
    }

    /// <summary>Up to three lines that fit, best first.</summary>
    public string[] Ask(string playerSays)
    {
        last = ben.Rerank(playerSays, k: 3);
        return System.Array.ConvertAll(last.Hits, h => lines[h.Id]);
    }

    /// <summary>Call this when the player picks one of the lines of the last <see cref="Ask"/>.</summary>
    public void Chosen(int index)
    {
        // With a single line there is nothing to compare, so nothing to learn. A ranking counts once.
        if (last == null || last.Hits.Length < 2) return;
        ben.Feedback(last, last.Hits[index].Id);
        last = null;
    }

    // Phones end apps without OnDestroy, so save when the app loses the screen.
    void OnApplicationPause(bool paused) { if (paused) Save(); }

    void OnDestroy()
    {
        Save();
        ben?.Dispose();
        ben = null;
    }

    void Save()
    {
        if (ben == null) return;
        byte[] state = ben.Save();
        if (state.Length > 0) File.WriteAllBytes(SavePath, state);
    }
}
