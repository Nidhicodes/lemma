def impl : Status → Event → Status
  | .created, .pay => .paid
  | .created, .cancel => .cancelled
  | .paid, .ship => .shipped
  | .paid, .cancel => .cancelled
  | .shipped, .deliver => .delivered
  | s, _ => s

theorem spec_holds : (∀ e, impl .delivered e = .delivered) ∧ (∀ e, impl .cancelled e = .cancelled) ∧ (∀ e, impl .created e ≠ .shipped) ∧ (∀ e, impl .created e ≠ .delivered) ∧ (∀ e, impl .shipped e ≠ .cancelled) ∧ impl .paid .ship = .shipped ∧ impl .created .pay = .paid := by
  refine ⟨?_, ?_, ?_, ?_, ?_, rfl, rfl⟩ <;> intro e <;> cases e <;> decide
