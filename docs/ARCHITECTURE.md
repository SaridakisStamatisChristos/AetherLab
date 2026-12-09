# Architecture

SDK and CLI share Workspace. SQLite catalog is authoritative and artifact blobs are content-addressed. Strict records and canonical serialization are separate from physical storage. No external adapters in A–F.
