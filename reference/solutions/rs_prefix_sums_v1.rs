let mut r: Vec<u64> = Vec::new();
let mut acc: u64 = 0;
let mut k: usize = 0;
while k < v.len()
    invariant
        k <= v.len(),
        r.len() == k,
        sum(v@) <= u64::MAX,
        acc as int == sum(v@.subrange(0, k as int)),
        forall|i: int| 0 <= i < r.len() ==> r[i] == sum(v@.subrange(0, i + 1)),
    decreases v.len() - k,
{
    proof {
        lemma_prefix_le(v@, k as int + 1);
        assert(v@.subrange(0, k as int + 1).drop_last() =~= v@.subrange(0, k as int));
    }
    acc = acc + v[k];
    r.push(acc);
    k = k + 1;
}
r
