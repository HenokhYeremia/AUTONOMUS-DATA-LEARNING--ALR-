//! ALR Desktop Shell — Tauri v2 Backend Library
//!
//! Bridges the Rust Runtime Layer with the TypeScript User Layer.
//! Communication flows through:
//! 1. Tauri invoke/events (Rust ↔ TypeScript)
//! 2. Event Bus bridge (Runtime ↔ Desktop)
//!
//! Engineering Guidelines:
//! - Architecture Rule 3: No Cross-Language Direct Calls
//! - Architecture Rule 7: No Visualization Mutates Runtime State
//! - TDR-2: Tauri v2+ Desktop Runtime
//! - TDR-8: Tauri bridge for Rust ↔ TypeScript communication

#![deny(missing_docs)]
#![forbid(unsafe_code)]