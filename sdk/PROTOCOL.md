# Federation v1 | offline client

The accepted profile is deliberately narrow. The charter is the exact realm record under schema SWKOTG/federation/1/realm. The outer manifest adds only version 1 and a list of lots. No registration or city record may supply trusted keys, policy, addresses or executable content.

## Wire bytes

Serialize the body with ASCII strings, keys in ascending order, no whitespace outside strings and no trailing newline. Sign those exact bytes with Ed25519. Insert signature as 128 lowercase hex characters, then serialize again. Each signed record is at most 4,096 bytes. The two pinned raw public keys come from independent trusted policy. The manifest pin is SHA-256 of all compact file bytes. The city digest is SHA-256 of just the compact signed charter. They serve different purposes. The charter alone does not bind the skyline.

The realm signs schema, physics_hash, rpc_digest, shard, city, planet, x, z, mode, revision, endless_jetpack, custom_xp and custom_pvp. Numbers on the wire use canonical decimal strings. The gateway must reserve the exact anchor and exclude all hubs. The policy floor is the last accepted revision. A verified ruleset requires a local approval flag. Custom modifiers stay inside the sandbox.

The directory signs schema SWKOTG/federation/1/registration, physics_hash, rpc_digest, shard, device, challenge and city_digest. Device labels in this profile use 1 to 64 lowercase letters, digits, underscores or hyphens. The example uses a fixed synthetic challenge for repeatable testing. A real gateway needs a fresh challenge per directory, paired source checks and duplicate rejection. Neither public fixture key has deployment authority.

The schema pins the runtime physics and RPC digests. The former covers the ordered movement, combat and extension source digests in the matching private build. The latter covers the canonical 189-entry scene RPC table. Public code checks equality only. Never accept new pins from a community upload. Independent operator review must authorize a new evaluator version.

## Boundary

Use realm.Connector(policy_bytes) on the trusted worker. After qualification and consent, call enter(manifest_bytes, registration_bytes, authenticated_shard, online, routed, consent). Supply trusted observations from the gateway. No socket is opened. Recheck heartbeat(online, routed, approved_manifest_pin) on every change. Any failed entry clears the session. A consumed instance cannot register again. On quarantine() or leave(), discard sandbox progress and return to the hub. There is no export path for rewards, accounts, equipment or characters.

The caller owns persistent replay protection, recovery snapshots and transport. A host must disable normal character import, promotion and mirroring for the entire visit. Never run author-supplied scripts on the gateway. The offline result is not a network admission certificate.
