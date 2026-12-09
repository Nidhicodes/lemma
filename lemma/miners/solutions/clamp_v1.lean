def impl (lo hi x : Nat) : Nat :=
  if x < lo then lo else if hi < x then hi else x

theorem spec_holds : ∀ lo hi x : Nat, lo ≤ hi →
    lo ≤ impl lo hi x ∧ impl lo hi x ≤ hi ∧ (lo ≤ x → x ≤ hi → impl lo hi x = x) := by
  intro lo hi x h
  unfold impl
  split
  · omega
  · split <;> omega
