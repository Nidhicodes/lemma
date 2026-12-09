def impl : List Nat → List Nat
  | [] => []
  | x :: xs => (x + x) :: impl xs

theorem lm_sum (l : List Nat) : lsum (impl l) = 2 * lsum l := by
  induction l with
  | nil => rfl
  | cons x xs ih => simp only [impl, lsum, ih]; omega

theorem lm_len (l : List Nat) : (impl l).length = l.length := by
  induction l with
  | nil => rfl
  | cons x xs ih => simp [impl, ih]

theorem spec_holds : ∀ l : List Nat, lsum (impl l) = 2 * lsum l ∧ (impl l).length = l.length :=
  fun l => ⟨lm_sum l, lm_len l⟩
