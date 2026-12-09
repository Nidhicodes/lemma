def impl : List Nat → List Nat → List Nat
  | [], ys => ys
  | x :: xs, ys => x :: impl xs ys

theorem lm_len (xs ys : List Nat) : (impl xs ys).length = xs.length + ys.length := by
  induction xs with
  | nil => simp [impl]
  | cons x xs ih => simp [impl, ih]; omega

theorem spec_holds : ∀ xs ys : List Nat, (impl xs ys).length = xs.length + ys.length ∧ impl [] ys = ys ∧ ∀ x : Nat, impl (x :: xs) ys = x :: impl xs ys :=
  fun xs ys => ⟨lm_len xs ys, rfl, fun _ => rfl⟩
