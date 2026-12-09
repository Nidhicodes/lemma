def impl (a b : Nat) : Nat := if a ≤ b then b - a else a - b

theorem spec_holds : ∀ a b : Nat, (a ≤ b → impl a b = b - a) ∧ (b ≤ a → impl a b = a - b) ∧ impl a b = impl b a := by
  intro a b
  unfold impl
  split <;> split <;> omega
