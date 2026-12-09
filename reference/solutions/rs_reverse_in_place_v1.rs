let n = v.len();
if n == 0 {
    return;
}
let mut lo: usize = 0;
let mut hi: usize = n - 1;
while lo < hi
    invariant
        v.len() == n,
        n == old(v).len(),
        lo + hi == n - 1,
        lo <= n,
        hi < n,
        forall|i: int| 0 <= i < lo ==> v[i] == old(v)[n - 1 - i],
        forall|i: int| hi < i < n ==> v[i] == old(v)[n - 1 - i],
        forall|i: int| lo <= i <= hi ==> v[i] == old(v)[i],
    decreases n - lo,
{
    let a = v[lo];
    let b = v[hi];
    v.set(lo, b);
    v.set(hi, a);
    lo = lo + 1;
    hi = hi - 1;
}
