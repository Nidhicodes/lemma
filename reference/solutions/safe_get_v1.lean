def impl : List Nat → Nat → Nat → Nat
  | [], _, d => d
  | x :: _, 0, _ => x
  | _ :: xs, i + 1, d => impl xs i d

theorem lm_out : ∀ (l : List Nat) (i d : Nat), l.length ≤ i → impl l i d = d := by
  intro l
  induction l with
  | nil => intro i d _; rfl
  | cons x xs ih =>
      intro i d h
      cases i with
      | zero => simp at h
      | succ i => exact ih i d (by simp at h; omega)

theorem spec_holds : ∀ (l : List Nat) (i d : Nat), (l.length ≤ i → impl l i d = d) ∧ (∀ x, impl (x :: l) 0 d = x) ∧ (∀ x, impl (x :: l) (i + 1) d = impl l i d) :=
  fun l i d => ⟨lm_out l i d, fun _ => rfl, fun _ => rfl⟩
