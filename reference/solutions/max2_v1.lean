def impl (a b : Nat) : Nat := if a ≤ b then b else a

theorem spec_holds : ∀ a b : Nat, a ≤ impl a b ∧ b ≤ impl a b ∧ (impl a b = a ∨ impl a b = b) := by
  intro a b
  unfold impl
  split <;> omega
