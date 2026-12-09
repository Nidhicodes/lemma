def impl (s : Nat × Nat) (amt : Nat) : Nat × Nat :=
  if amt ≤ s.1 then (s.1 - amt, s.2 + amt) else s

theorem spec_holds : ∀ (s : Nat × Nat) (amt : Nat), (impl s amt).1 + (impl s amt).2 = s.1 + s.2 ∧ (amt ≤ s.1 → impl s amt = (s.1 - amt, s.2 + amt)) ∧ (s.1 < amt → impl s amt = s) := by
  intro s amt
  unfold impl
  split
  · refine ⟨by simp; omega, fun _ => rfl, fun h => by omega⟩
  · refine ⟨rfl, fun h => by omega, fun _ => rfl⟩
