# Build and reproduce

From the repository root:

```bash
cd cortex-rs && cargo check --workspace --all-targets      # cortex-ben, cortex-ltr, ben-ffi
cd cortex-rs && cargo test --release -p ben-ffi             # C ABI for games and Python
```

* C ABI, header and engine examples (C, C++, C#, Unity, Unreal, Godot, Python): `cortex-rs/crates/ben-ffi`.
* Ben v1 reranker and base model: `cortex-rs/crates/cortex-ltr`.
* Experiment with protocol, report and results: `bench/experimental-ben-physics`.

License: Apache-2.0, see [LICENSE](LICENSE).
