// Ben for C#: Unity, Godot (.NET) and plain .NET. One file, no packages, no unsafe code.
using System;
using System.Runtime.InteropServices;
using System.Text;

namespace Cachly.Ben
{
    [StructLayout(LayoutKind.Sequential)]
    public struct Hit
    {
        public ulong Id;
        /// <summary>Orders the hits of one call. Not a probability.</summary>
        public float Score;
    }

    /// <summary>Best first. Hand it to <see cref="Ben.Feedback"/>, once.</summary>
    public sealed class Ranking
    {
        public Hit[] Hits = Array.Empty<Hit>();
        internal ulong Ticket;
    }

    public sealed class BenException : Exception
    {
        /// <summary>A BEN_E* code from ben_ocdb.h.</summary>
        public readonly int Code;

        public BenException(int code) : base("Ben: error " + code + ", see ben_ocdb.h") { Code = code; }
    }

    public sealed class Ben : IDisposable
    {
        public const int MaxPool = 50;
        const uint AbiVersion = 1;

        readonly Handle handle;

        public Ben()
        {
            if (Native.ben_abi_version() != AbiVersion) throw new DllNotFoundException("ben_ocdb has another ABI version");
            handle = Native.ben_create();
            if (handle.IsInvalid) throw new OutOfMemoryException("ben_create failed");
        }

        public void Dispose() => handle.Dispose();

        /// <summary>Adds a document or replaces the one with this id.</summary>
        public void Add(ulong id, string text) => Check(Native.ben_add_doc(handle, id, Utf8(text)));

        /// <summary>Best k documents. Without candidates: search in all. With: order exactly these, at most 50.</summary>
        public Ranking Rerank(string query, ulong[] candidates = null, int k = 10)
        {
            var r = new Ranking();
            if (k < 1) throw new ArgumentOutOfRangeException(nameof(k));
            // How an empty array reaches C depends on the runtime. Null would mean "all documents".
            if (candidates != null && candidates.Length == 0) return r;
            var hits = new Hit[Math.Min(k, MaxPool)];
            int n = Check(Native.ben_rerank(handle, Utf8(query), candidates, Size(candidates?.Length ?? 0), hits,
                Size(hits.Length), out r.Ticket));
            Array.Resize(ref hits, n);
            r.Hits = hits;
            return r;
        }

        /// <summary>Learns that the helped documents were better than the rest of the ranking.</summary>
        /// <returns>False if feedback contradicted itself for so long that all learning was dropped.</returns>
        public bool Feedback(Ranking ranking, params ulong[] helped) =>
            Check(Native.ben_feedback(handle, ranking.Ticket, helped, Size(helped.Length))) == 0;

        /// <summary>What was learned, for the save game. Empty if nothing was.</summary>
        public byte[] Save()
        {
            var state = new byte[Check(Native.ben_save(handle, null, Size(0)))];
            Array.Resize(ref state, (int)Check(Native.ben_save(handle, state, Size(state.Length))));
            return state;
        }

        public void Load(byte[] state) => Check(Native.ben_load(handle, state, Size(state.Length)));

        static UIntPtr Size(int n) => new UIntPtr((uint)n);

        static int Check(int code) => code < 0 ? throw new BenException(code) : code;
        static long Check(long code) => code < 0 ? throw new BenException((int)code) : code;

        static byte[] Utf8(string s)
        {
            // C would silently stop reading at a zero character.
            if (s.IndexOf('\0') >= 0) throw new ArgumentException("text contains a zero character");
            return Encoding.UTF8.GetBytes(s + "\0");
        }

        /// <summary>Keeps the native object alive during a call and frees it exactly once.</summary>
        sealed class Handle : SafeHandle
        {
            public Handle() : base(IntPtr.Zero, true) { }
            public override bool IsInvalid => handle == IntPtr.Zero;
            protected override bool ReleaseHandle()
            {
                Native.ben_free(handle);
                return true;
            }
        }

        static class Native
        {
#if (UNITY_IOS || UNITY_TVOS || UNITY_VISIONOS) && !UNITY_EDITOR
            const string Lib = "__Internal"; // linked statically: libben_ocdb.a
#else
            const string Lib = "ben_ocdb";
#endif
            const CallingConvention Abi = CallingConvention.Cdecl;

            [DllImport(Lib, CallingConvention = Abi)] public static extern uint ben_abi_version();
            [DllImport(Lib, CallingConvention = Abi)] public static extern Handle ben_create();
            [DllImport(Lib, CallingConvention = Abi)] public static extern void ben_free(IntPtr ben);
            [DllImport(Lib, CallingConvention = Abi)] public static extern int ben_add_doc(Handle ben, ulong id, byte[] text);
            [DllImport(Lib, CallingConvention = Abi)]
            public static extern int ben_rerank(Handle ben, byte[] query, ulong[] candidates, UIntPtr nCandidates,
                [Out] Hit[] hits, UIntPtr k, out ulong ticket);
            [DllImport(Lib, CallingConvention = Abi)]
            public static extern int ben_feedback(Handle ben, ulong ticket, ulong[] helped, UIntPtr nHelped);
            [DllImport(Lib, CallingConvention = Abi)]
            public static extern long ben_save(Handle ben, [Out] byte[] buffer, UIntPtr capacity);
            [DllImport(Lib, CallingConvention = Abi)]
            public static extern int ben_load(Handle ben, byte[] state, UIntPtr length);
        }
    }
}
