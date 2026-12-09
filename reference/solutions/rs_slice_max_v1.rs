let mut m = v[0];
let mut k: usize = 1;
while k < v.len()
    invariant
        1 <= k <= v.len(),
        forall|i: int| 0 <= i < k ==> v[i] <= m,
        exists|i: int| 0 <= i < k && v[i] == m,
    decreases v.len() - k,
{
    if v[k] > m {
        m = v[k];
    }
    k = k + 1;
}
m
