# Realm City | Dawn Quay

[![Godot 4.6.3](https://img.shields.io/badge/Godot-4.6.3-1967ac.svg)](https://github.com/augmentation-ai/Swkotg)
[![Source available BSL-1.1](https://img.shields.io/badge/Source%20available-BSL--1.1-1967ac.svg)](LICENSE)

[Game demo](https://youtu.be/ARjuUipuNbs) | [YouTube](https://www.youtube.com/@swkotg) | [Hosting rights](COMMERCIAL-LICENSING.md) | [Report a concern](SECURITY.md)

Build a skyline around two luminous canals. Fork the Godot 4.6.3 base, design your district and run the Shard Qualification Gate. A city that passes can be submitted for operator review. Only an approved, paired city can join the galaxy. This preview runs entirely offline.

**Source available under [Business Source License 1.1](LICENSE) (BUSL-1.1).** Read [hosting rights](COMMERCIAL-LICENSING.md), [branding](TRADEMARK.md), [contributions](CLA.md) and [safe submission](SECURITY.md) before sharing.

## Explore the starter

Run these commands from a trusted copy on Linux with Godot 4.6.3, Python 3.11+ and OpenSSL 3 at /usr/bin/openssl. No package downloads are needed.

Open the project with `godot --path .` for interactive use. For the same offline checks as CI, run these three Python commands. The last command adds a local Godot smoke test.

    python3 -IB tools/shard-qualify.py examples/starter-realm-city \
      --policy tests/fixtures/policy.json --registration tests/fixtures/registration.json
    python3 -IB tests/test_city.py
    python3 -IB tests/mutate.py
    godot --headless --path . -s res://tests/smoke.gd

Drag or swipe to orbit. Scroll to zoom. Space toggles automatic movement. The bundled charter, directory registration and policy are a reproducible example. QUALIFIED_OFFLINE confirms this snapshot only. No account, endpoint or production credential is included.

## Design a district

1. Edit the buildings array in examples/starter-realm-city/realm-city.json in your own copy. Each lot has integer x and z between -5 and 5, excluding zero. Keep both main lanes clear. Place one tower per lot. Levels range from 1 through 12. Tones 0, 1 and 2 give turquoise, amber and violet accents. Violet roofs use eight-sided drums.
2. Open the trusted local preview. The optional mount_preview_banner hook accepts your own licensed Texture2D up to 512 pixels square in a local build. Leave imported art and custom scripts outside submissions.
3. Save compact, sorted ASCII JSON without a final newline. Any edit changes the reviewed pin. A reviewer computes a new pin from reviewed bytes. Only the operator can issue a replacement charter or registration. Never treat a contributor-provided policy as approval.
4. Submit only the single declarative city file for review. The [format](sdk/realm-city.schema.json) and [federation guide](sdk/PROTOCOL.md) describe the checks. The host must also review rights, performance, behavior and the proposed location independently.

## Mobile design envelope

The compatibility renderer uses solid colors, no city textures and no shadows. Limit the city to 24 towers, 128 one-surface primitives and 1,700 triangles. Reserve 4 MiB for texture data, with zero permitted in this data-only profile. The starter uses 18 towers, 119 surfaces and 1,548 triangles. Counts exclude the camera, environment, interface and engine overhead. Surface counts estimate geometry submissions. Confirm actual GPU calls, timing and memory on target devices before accepting a 60 fps target. Headless checks cannot certify frame rate.
