# 0011 A law runs in phases, and a step names the phases it may stand in

- Date: 2026-12-30
- Status: settled; built. Replaces decision 0008 of the first engine (in the private
  notebook) in one point: there, nothing was declared beyond what a step reads and
  writes, and the stages of a law were derived.

## Context

Reads and writes catch a step that comes too early for its facts. They do not catch a
step that is in the wrong part of the law: a chamber size set after the counting
would still run. The maintainer asked for phases, with some steps allowed only in certain
ones. In October the worry was that a step might belong to several bands.

## Decision

- A law lists its steps phase by phase (`Phase`).
- Each kind of step names the phases it may stand in, one or several, or none for
  any (`Step.phases`). So a step can belong to several phases, which answers the
  worry of October.
- A step in a wrong phase and a phase named twice are refused when the law is created.
- The phases of an election are frame, count, qualify, allocate and form. They were
  read from the two laws on record, where the first engine already grouped the steps
  as counting, electing and qualifying, and allocating.
- The trace records the phase of every entry.
- The named sequences of 0008 are gone. A block of steps that a loop repeats is a
  plain tuple, written once.

## What it costs

A new kind of step has to say where it belongs. A country whose law has another shape
names its own phases; the engine knows none by name.
