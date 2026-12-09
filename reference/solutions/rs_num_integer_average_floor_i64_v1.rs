proof {
    assert(((a & b) as i128) * 2 + ((a ^ b) as i128) == (a as i128) + (b as i128)) by (bit_vector);
    assert(((a ^ b) >> 1u64) as i128 * 2 <= (a ^ b) as i128) by (bit_vector);
    assert(((a ^ b) as i128) < (((a ^ b) >> 1u64) as i128) * 2 + 2) by (bit_vector);
    assert(((a & b) as i128) + (((a ^ b) >> 1u64) as i128) <= i64::MAX as i128) by (bit_vector);
    assert(((a & b) as i128) + (((a ^ b) >> 1u64) as i128) >= i64::MIN as i128) by (bit_vector);
}
(a & b) + ((a ^ b) >> 1)
