proof {
    assert(((a & b) as u128) * 2 + ((a ^ b) as u128) == (a as u128) + (b as u128)) by (bit_vector);
    assert((a ^ b) >> 1u64 == (a ^ b) / 2) by (bit_vector);
}
(a & b) + ((a ^ b) >> 1)
