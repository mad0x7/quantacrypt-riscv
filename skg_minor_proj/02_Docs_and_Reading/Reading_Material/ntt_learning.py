"""A guided NTT lesson using small numbers you can check by hand.

Requires Python 3.8+; no packages needed. Running the file prints the lesson.
Read in this order: ntt_direct -> butterfly -> ntt -> intt -> main.

Vocabulary:
  coefficients : [a0, a1, ...] means a0 + a1*x + ...
  q            : modulus; calculations wrap around modulo q
  N            : number of coefficients (a power of two here)
  root         : an N-th root of unity modulo q, also called omega
  twiddle      : a power of root used in a butterfly

This teaches a cyclic NTT. ML-DSA's negacyclic ring is introduced at the end;
this is an educational model, not a drop-in ML-DSA implementation.
"""


def check_parameters(n, root, q):
    """Check length and root order. For this lesson, choose a PRIME q."""
    # A power of two has one set bit; n & (n - 1) clears that bit.
    if n < 1 or n & (n - 1):
        raise ValueError("N must be a positive power of two: 1, 2, 4, 8, ...")
    if q < 2 or (q - 1) % n != 0:
        raise ValueError("Choose a prime q such that N divides q - 1.")
    if pow(root, n, q) != 1:
        raise ValueError("root^N must equal 1 modulo q.")
    # For a power-of-two N, this also rules out every smaller root order.
    if n > 1 and pow(root, n // 2, q) == 1:
        raise ValueError("This root repeats too early; its order must be N.")


def ntt_direct(values, root, q):
    """Evaluate A(x) at 1, root, root^2, ..., root^(N-1), modulo q.

    A[k] = sum(a[j] * root^(j*k)) mod q.
    This simple definition takes O(N^2) arithmetic operations.
    """
    check_parameters(len(values), root, q)
    result = []
    for k in range(len(values)):
        total = 0
        for j, coefficient in enumerate(values):
            total += coefficient * pow(root, j * k, q)
        result.append(total % q)
    return result


def butterfly(u, v, twiddle, q):
    """One modular multiply followed by an add and a subtract.

    This is the arithmetic block you will eventually build in RTL:
        t      = twiddle * v mod q
        top    = u + t mod q
        bottom = u - t mod q
    Python's % gives a nonnegative residue, including for negative inputs.
    RTL must implement the reduction explicitly and use sufficient bit widths.
    """
    t = twiddle * v % q
    return (u + t) % q, (u - t) % q


def ntt(values, root, q, trace=False):
    """Compute the same NTT by recursively combining smaller transforms.

    A(x) = E(x^2) + x*O(x^2), where E/O contain even/odd coefficients.
    At x=root^k, the smaller transforms therefore use root^2.
    Since root^(N/2) = -1 mod prime q, the paired output uses subtraction.
    The transform has log2(N) stages and N/2 butterflies per stage.
    Outputs are in the same natural order as ntt_direct.
    """
    check_parameters(len(values), root, q)

    def transform(coefficients, omega, depth):
        n = len(coefficients)
        if n == 1:
            return [coefficients[0] % q]

        indent = "  " * depth  # Indentation shows the recursion, not clock cycles.
        if trace:
            print(f"{indent}Split {coefficients}: even={coefficients[::2]},"
                  f" odd={coefficients[1::2]}; smaller root={omega * omega % q}")
        even = transform(coefficients[::2], omega * omega % q, depth + 1)
        odd = transform(coefficients[1::2], omega * omega % q, depth + 1)

        result = [0] * n
        for k in range(n // 2):
            twiddle = pow(omega, k, q)
            top, bottom = butterfly(even[k], odd[k], twiddle, q)
            result[k] = top
            result[k + n // 2] = bottom
            if trace:
                t = twiddle * odd[k] % q
                print(f"{indent}  N={n}, k={k}: u={even[k]}, v={odd[k]},"
                      f" w={twiddle}; t=w*v mod {q}={t}")
                print(f"{indent}    output[{k}]={top},"
                      f" output[{k + n // 2}]={bottom}")
        return result

    return transform(values, root, 0)


def intt(values, root, q, trace=False):
    """Use the inverse root, then multiply every coefficient by N^(-1).

    pow(x, -1, q) is a MODULAR inverse: x * inverse = 1 mod q.
    It is different from the ordinary fraction 1/x.
    """
    check_parameters(len(values), root, q)
    inverse_root = pow(root, -1, q)
    inverse_n = pow(len(values), -1, q)
    unscaled = ntt(values, inverse_root, q, trace=trace)
    recovered = [value * inverse_n % q for value in unscaled]
    if trace:
        print(f"Inverse root={inverse_root}; inverse N={inverse_n}")
        print(f"Before scaling: {unscaled}")
        print(f"After multiplying by inverse N modulo {q}: {recovered}")
    return recovered


def multiply_direct(a, b, q, negacyclic=False):
    """Schoolbook multiplication, independent of NTT, to check our result.

    Cyclic:     x^N = +1, so overflowing terms wrap with a plus sign.
    Negacyclic: x^N = -1, so overflowing terms wrap with a minus sign.
    Both input lists have N coefficients; their product has degree <= 2N-2.
    """
    if not a or len(a) != len(b):
        raise ValueError("Use two nonempty coefficient lists of equal length.")
    n = len(a)
    result = [0] * n
    for i, ai in enumerate(a):
        for j, bj in enumerate(b):
            degree = i + j
            sign = -1 if negacyclic and degree >= n else 1
            index = degree % n
            result[index] = (result[index] + sign * ai * bj) % q
    return result


def main():
    # EDIT HERE after working through the default four-coefficient example.
    q, root = 17, 4
    a = [1, 2, 3, 4]  # A(x) = 1 + 2*x + 3*x^2 + 4*x^3
    b = [2, 1, 0, 0]  # B(x) = 2 + x; trailing zeros keep the same length.
    n = len(a)
    check_parameters(n, root, q)
    if len(b) != n:
        raise ValueError("A and B must have the same number of coefficients.")

    print("1. COEFFICIENTS AND MODULAR ARITHMETIC")
    print(f"a={a} represents a polynomial; list index = power of x.")
    print(f"All arithmetic uses q={q}: for example, (1-3) % {q} = {(1-3) % q}.")
    print("NTT uses exact modular arithmetic rather than complex numbers.")

    print("\n2. ROOT OF UNITY AND DIRECT EVALUATION")
    points = [pow(root, k, q) for k in range(n)]
    print(f"N={n}, root={root}; root^N mod q={pow(root, n, q)}.")
    print(f"Root powers before returning to 1: {points}")
    print("These are the evaluation points. A root that repeats early will fail.")
    print("In the sums below, each power of x is reduced modulo q first.")
    direct = ntt_direct(a, root, q)
    for k, point in enumerate(points):
        terms = [coefficient * pow(point, j, q) for j, coefficient in enumerate(a)]
        expression = " + ".join(str(term) for term in terms)
        print(f"  k={k}: A({point}) = ({expression}) mod {q} = {direct[k]}")

    print("\n3. BUTTERFLIES: THE FASTER WAY TO GET THE SAME VALUES")
    print("Split even/odd coefficient indices, transform them, then combine.")
    transformed = ntt(a, root, q, trace=True)
    print(f"Direct NTT:    {direct}\nButterfly NTT: {transformed}")
    assert transformed == direct, "Butterflies disagree with direct evaluation."
    stages = n.bit_length() - 1
    print(f"N={n}: {stages} stages, {n // 2 * stages} butterflies total.")
    print("For N=256: 8 stages and 1024 butterflies; arithmetic work is O(N log N).")

    print("\n4. INVERSE NTT: RECOVER THE COEFFICIENTS")
    inverse_root, inverse_n = pow(root, -1, q), pow(n, -1, q)
    print(f"root * inverse_root mod q = {root} * {inverse_root} mod {q} = 1")
    print(f"N * inverse_N mod q = {n} * {inverse_n} mod {q} = 1")
    print("Using the inverse root alone gives N times the original coefficients.")
    recovered = intt(transformed, root, q, trace=True)
    assert recovered == [value % q for value in a], "Inverse recovery failed."

    print("\n5. POLYNOMIAL MULTIPLICATION THROUGH THE NTT")
    print("At each evaluation point: (A*B)(x) = A(x) * B(x).")
    transformed_b = ntt(b, root, q)
    pointwise = []
    for k in range(n):
        value = transformed[k] * transformed_b[k] % q
        pointwise.append(value)
        print(f"  k={k}: {transformed[k]} * {transformed_b[k]} mod {q} = {value}")
    product = intt(pointwise, root, q)
    expected = multiply_direct(a, b, q)
    print(f"Inverse NTT of pointwise products: {product}")
    print(f"Independent schoolbook check:      {expected}")
    assert product == expected, "NTT multiplication disagrees with schoolbook."
    print(f"The result is modulo x^{n} - 1: x^{n} wraps to +1.")

    print("\n6. THE CONNECTION TO ML-DSA")
    print(f"In a negacyclic ring, x^{n} wraps to -1 instead.")
    print(f"Same inputs, negacyclic product: {multiply_direct(a, b, q, True)}")
    print("For the default inputs, the x^4 term is 4*x^4:")
    print("  cyclic constant:     2 + 4 = 6 modulo 17")
    print("  negacyclic constant: 2 - 4 = 15 modulo 17")
    print("ML-DSA uses N=256, q=8380417, and the ring modulo x^256 + 1.")
    print("A full negacyclic NTT needs a root of order 2N; one approach twists")
    print("coefficients before a cyclic NTT and untwists after the inverse.")
    print("Matching its reference also requires the correct ordering, twiddles,")
    print("and coefficient representation, including Montgomery arithmetic.")
    print("An FPGA schedules butterflies over clock cycles and coefficient memory;")
    print("the Python recursion illustrates the math, not a hardware schedule.")

    print("\n7. TRY THESE YOURSELF -- PREDICT FIRST, THEN RUN")
    print("1) With q=17, root=4: predict ntt([1, 0, 0, 0], root, q).")
    print("2) Predict ntt([0, 1, 0, 0], root, q). Think about A(x)=x.")
    print("3) Predict ntt([1, 1, 1, 1], root, q). Why do some outputs cancel?")
    print("4) Change a and b above; all three correctness checks should still pass.")
    print("5) Try eight coefficients: q=17, root=2; pad both lists to length eight.")
    print("6) Try root=1 with N=4. Read why the parameter check rejects it.")
    print("\nPASS: direct evaluation, inverse recovery, and multiplication agree.")


# Exercise answers (read after trying):
# 1) [1, 1, 1, 1]  2) [1, 4, 16, 13]  3) [4, 0, 0, 0]
if __name__ == "__main__":
    main()
