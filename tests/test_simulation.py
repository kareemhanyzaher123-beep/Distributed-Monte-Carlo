import math
import pytest
from simulation import partial, estimates

@pytest.mark.parametrize('n',[1,99999,100001,700003])
@pytest.mark.parametrize('size',[1,2,3,6,8])
def test_rank_partition(n,size):
    serial=partial(n,42)
    parts=[partial(n,42,r,size) for r in range(size)]
    assert sum(p[0] for p in parts)==serial[0]
    assert sum(p[2] for p in parts)==n
    assert math.isclose(sum(p[1] for p in parts),serial[1],rel_tol=1e-12,abs_tol=1e-12)

def test_accuracy():
    r=estimates(*partial(1_000_000,42))
    assert r['pi_error'] < .01
    assert r['integral_error'] < .003

def test_invalid_samples():
    with pytest.raises(ValueError): partial(0,42)
