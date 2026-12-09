def insertSorted (x : Nat) : List Nat → List Nat
  | [] => [x]
  | y :: ys => if x ≤ y then x :: y :: ys else y :: insertSorted x ys

def impl : List Nat → List Nat
  | [] => []
  | x :: xs => insertSorted x (impl xs)

theorem insertSorted_perm (x : Nat) : ∀ l : List Nat, List.Perm (insertSorted x l) (x :: l)
  | [] => List.Perm.refl _
  | y :: ys => by
      by_cases h : x ≤ y
      · simp only [insertSorted, if_pos h]
        exact List.Perm.refl _
      · simp only [insertSorted, if_neg h]
        exact (List.Perm.cons y (insertSorted_perm x ys)).trans (List.Perm.swap x y ys)

theorem insertSorted_sorted (x : Nat) : ∀ {l : List Nat}, Sorted l → Sorted (insertSorted x l)
  | _, Sorted.nil => Sorted.single x
  | _, Sorted.single a => by
      by_cases h : x ≤ a
      · simp only [insertSorted, if_pos h]
        exact Sorted.cons x a [] h (Sorted.single a)
      · simp only [insertSorted, if_neg h]
        exact Sorted.cons a x [] (by omega) (Sorted.single x)
  | _, Sorted.cons a b l hab hs => by
      have ih := insertSorted_sorted x hs
      by_cases hxa : x ≤ a
      · simp only [insertSorted, if_pos hxa]
        exact Sorted.cons x a _ hxa (Sorted.cons a b l hab hs)
      · simp only [insertSorted, if_neg hxa]
        by_cases hxb : x ≤ b
        · simp only [insertSorted, if_pos hxb] at ih ⊢
          exact Sorted.cons a x _ (by omega) ih
        · simp only [insertSorted, if_neg hxb] at ih ⊢
          exact Sorted.cons a b _ hab ih

theorem impl_sorted : ∀ l : List Nat, Sorted (impl l)
  | [] => Sorted.nil
  | x :: xs => insertSorted_sorted x (impl_sorted xs)

theorem impl_perm : ∀ l : List Nat, List.Perm (impl l) l
  | [] => List.Perm.refl _
  | x :: xs => (insertSorted_perm x (impl xs)).trans (List.Perm.cons x (impl_perm xs))

theorem spec_holds : ∀ l : List Nat, Sorted (impl l) ∧ List.Perm (impl l) l :=
  fun l => ⟨impl_sorted l, impl_perm l⟩
