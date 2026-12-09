def impl : List Nat → Nat
  | [] => 0
  | x :: xs => x + impl xs

theorem spec_holds : impl [] = 0 ∧ ∀ (x : Nat) (xs : List Nat), impl (x :: xs) = x + impl xs :=
  ⟨rfl, fun _ _ => rfl⟩
