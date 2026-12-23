# Ben as a C library

Search and rerank short texts inside your own process, and learn from what the user picks. One shared library
(about 0.7 MB on Linux), one header, no model download, no GPU, no network, no third-party code.

```c
#include "ben_ocdb.h"

ben_t *ben = ben_create();
ben_add_doc(ben, 1, "Healing potion: restores health slowly over time");
ben_add_doc(ben, 2, "Healing potion recipe for the alchemist");

ben_hit hits[3];
uint64_t ticket;
int32_t n = ben_rerank(ben, "healing potion", NULL, 0, hits, 3, &ticket);  /* NULL: search all documents */

uint64_t clicked = hits[1].id;
ben_feedback(ben, ticket, &clicked, 1);                                    /* better than the other hits */
ben_free(ben);
```

The header, [`include/ben_ocdb.h`](include/ben_ocdb.h), is the full reference.

## Build

Needs [Rust](https://rustup.rs). From `cortex-rs/`:

```bash
cargo build --release -p ben-ffi        # target/release/: libben_ocdb.so, libben_ocdb.dylib or ben_ocdb.dll, and the static library
bash crates/ben-ffi/tests/smoke.sh      # uses it from C, C++, Python and, with dotnet installed, C#
```

For another platform add `--target`, after `rustup target add`.

| Target | State |
|---|---|
| Linux x86-64 | full test suite |
| Linux ARM64 | C smoke test passes in QEMU; not run on a device |
| Windows x86-64 | the DLL builds with MinGW; **not run on Windows**. Unreal needs the `x86_64-pc-windows-msvc` target, not built yet |
| iOS, Android ARM64 | the static library builds; **not run**. A shared library for Android needs the NDK linker |
| macOS | not built yet |
| Consoles, WebGL | not supported |

There are no prebuilt downloads yet.

## Engines and languages

| | Copy | State |
|---|---|---|
| Python 3 | [`ben.py`](examples/python/ben.py), library next to it | tested |
| C++17 | [`ben.hpp`](examples/cpp/ben.hpp), header | tested, also without exceptions and RTTI |
| .NET | [`Ben.cs`](examples/csharp/Ben.cs) | tested with .NET 8 |
| Unity | `Ben.cs` and [`BenDialogue.cs`](examples/unity/BenDialogue.cs) to `Assets/`, library to `Assets/Plugins/` | compiles against the assemblies of Unity 2021.3; **not run in the editor** |
| Godot 4, .NET build | `Ben.cs` and [`BenDialogue.cs`](examples/godot/BenDialogue.cs) into the project | compiles against GodotSharp 4.3; **not run in the editor** |
| Unreal | [`Ben/`](examples/unreal/Ben) to `Source/`, with `ben_ocdb.h` and `ben.hpp` in `Public/` | compiled only against stand-ins for the engine types; **not built with Unreal** |

* **Unity:** in the inspector of the library choose the platform and CPU it is for.
* **Godot:** .NET looks for the library next to the game's assembly. In the `.csproj`:
  `<None Include="ben_ocdb.dll" CopyToOutputDirectory="PreserveNewest" />`. GDScript can call the node; the standard
  build of Godot without .NET would need a GDExtension, which does not exist yet.
* **Unreal:** the libraries belong in `Source/Ben/ThirdParty/<Platform>/`, see `Ben.Build.cs`.

## What to expect

* **It matches words, not meaning.** "heal me" does not find "restores vitality". A search finds only documents with
  at least one identical word, so "potions" misses "potion". Among given candidates, words with the same first five letters
  count as well. Put the words your players use into the text.
* **Learning decides between similar documents.** One click can turn a close call. To resist wrong clicks, learning moves
  a score by less than 1 point at first and by less than 4 once it has proven itself, so it never lifts a document without
  a common word above a good match. On public benchmarks the benefit became measurable from about 25 feedbacks on
  ([`cortex-ltr`](../cortex-ltr/README.md)).
* **Documents live in memory** and must be added again after a start. Only what was learned can be saved (62 KB).
* **This is not openCacheDB's durable store.** `opencachedb-hot` stores usage events in a data folder, needs Arrow,
  Parquet and Unix file calls, and does not run on Windows. What both share is the ranking: BM25+ picks up to 50
  candidates, Ben v1 orders them.

Measured on one Linux x86-64 server core, through Python, documents of 20 to 50 words:

| Call | Median | 99th percentile |
|---|---:|---:|
| order 20 given candidates, 50 documents | 0.20 ms | 0.34 ms |
| feedback | 0.08 ms | 0.16 ms |
| search 10,000 documents | 10.3 ms | 13.5 ms |

Searching reads every document, so the time grows with their number: keep it off the render thread, or pass candidates.
No console, phone or headset has been measured.

## Safety

* A Rust panic never crosses into your code. It becomes `BEN_EPANIC`, and that handle refuses further work. Running out of
  memory still ends the process.
* `tests/smoke.sh` fails if the library exports anything but `ben_*` or imports a function that opens a socket or starts a
  program.
* C cannot check your pointers: a freed handle or a buffer smaller than `k` is undefined behaviour, as everywhere in C.

Licence: Apache-2.0, see [LICENSE](../../../LICENSE) in the repository root.
