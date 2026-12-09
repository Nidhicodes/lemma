def impl (x : Nat) : List Nat → Nat
  | [] => 0
  | y :: ys => (if y = x then 1 else 0) + impl x ys

theorem lm_app (x : Nat) (l1 l2 : List Nat) : impl x (l1 ++ l2) = impl x l1 + impl x l2 := by
  induction l1 with
  | nil => simp [impl]
  | cons y ys ih => simp only [List.cons_append, impl, ih]; omega

theorem lm_le (x : Nat) (l : List Nat) : impl x l ≤ l.length := by
  induction l with
  | nil => simp [impl]
  | cons y ys ih => simp only [impl, List.length_cons]; split <;> omega

theorem spec_holds : ∀ (x : Nat) (l1 l2 : List Nat), impl x [] = 0 ∧ impl x (l1 ++ l2) = impl x l1 + impl x l2 ∧ impl x l1 ≤ l1.length :=
  fun x l1 l2 => ⟨rfl, lm_app x l1 l2, lm_le x l1⟩
