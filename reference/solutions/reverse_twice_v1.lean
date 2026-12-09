def impl : List Nat → List Nat
  | [] => []
  | x :: xs => impl xs ++ [x]

theorem lm_impl_append (l : List Nat) (x : Nat) : impl (l ++ [x]) = x :: impl l := by
  induction l with
  | nil => rfl
  | cons y ys ih => simp [impl, ih]

theorem lm_impl_impl (l : List Nat) : impl (impl l) = l := by
  induction l with
  | nil => rfl
  | cons y ys ih => simp [impl, lm_impl_append, ih]

theorem lm_impl_length (l : List Nat) : (impl l).length = l.length := by
  induction l with
  | nil => rfl
  | cons y ys ih => simp [impl, ih]

theorem spec_holds : ∀ l : List Nat,
    impl (impl l) = l ∧ (impl l).length = l.length ∧ ∀ x : Nat, impl (l ++ [x]) = x :: impl l :=
  fun l => ⟨lm_impl_impl l, lm_impl_length l, lm_impl_append l⟩
