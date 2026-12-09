def impl : List Nat → Nat
  | [] => 0
  | x :: xs => if impl xs ≤ x then x else impl xs

theorem lm_upper : ∀ l : List Nat, ∀ x, x ∈ l → x ≤ impl l
  | [], _, h => by cases h
  | y :: ys, x, h => by
      have ih := lm_upper ys
      simp only [impl]
      cases h with
      | head => split <;> omega
      | tail _ hm =>
          have := ih x hm
          split <;> omega

theorem lm_step (y : Nat) (ys : List Nat) : impl (y :: ys) = if impl ys ≤ y then y else impl ys := rfl

theorem lm_mem : ∀ l : List Nat, l ≠ [] → impl l ∈ l
  | [], h => absurd rfl h
  | [y], _ => by simp [impl]
  | y :: z :: zs, _ => by
      have ih := lm_mem (z :: zs) (by simp)
      rw [lm_step y (z :: zs)]
      by_cases h : impl (z :: zs) ≤ y
      · rw [if_pos h]; exact List.Mem.head _
      · rw [if_neg h]; exact List.Mem.tail _ ih

theorem spec_holds : ∀ l : List Nat, (∀ x, x ∈ l → x ≤ impl l) ∧ (l ≠ [] → impl l ∈ l) :=
  fun l => ⟨lm_upper l, lm_mem l⟩
