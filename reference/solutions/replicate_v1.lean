def impl : Nat → Nat → List Nat
  | 0, _ => []
  | n + 1, x => x :: impl n x

theorem lm_len (n x : Nat) : (impl n x).length = n := by
  induction n with
  | zero => rfl
  | succ n ih => simp [impl, ih]

theorem lm_mem (n x : Nat) : ∀ y, y ∈ impl n x → y = x := by
  induction n with
  | zero => intro y h; cases h
  | succ n ih =>
      intro y h
      cases h with
      | head => rfl
      | tail _ h => exact ih y h

theorem spec_holds : ∀ (n x : Nat), (impl n x).length = n ∧ (∀ y, y ∈ impl n x → y = x) ∧ impl (n + 1) x = x :: impl n x :=
  fun n x => ⟨lm_len n x, lm_mem n x, rfl⟩
