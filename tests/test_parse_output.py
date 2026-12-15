import math

from pipeline.parse_output import parse_output


def test_parses_plain_numbers():
    out = parse_output(" STRESS = 12.5\n LOAD = -3.25D+02\n")
    assert out == {"STRESS": 12.5, "LOAD": -325.0}


def test_parses_nan_and_inf():
    out = parse_output(" A = NaN\n B = Infinity\n C = -Infinity\n D = +Inf\n")
    assert out == {"A": "NaN", "B": "Inf", "C": "-Inf", "D": "Inf"}


def test_parses_overflow_stars_as_overflow():
    assert parse_output(" STRESS = *********") == {"STRESS": "OVERFLOW"}



SAMPLE = """1


 C=1.01*(RP+RG);             INTERSECTING ANGLE=  5.0 (M)




        FEE1(D)        FEE2(D)        K-ERROR(S)     RP             RG

      -1.0000000     -0.4999862      0.0495999      1.0028518      2.0274048
       0.0000000      0.0000000      0.0000000      1.0086815      2.0213265
       1.0000000            NaN       Infinity***************      2.0153629


 FIND THE WORKING RANGE FOR ONE TOOTH:

 (  -9.00----   0.00):      9.0018505
 (  -8.50----   0.50):      9.0016036


 WORKING RANGE FOR THE GEAR TOOTH:   -5.50----   3.50
 THE MAXIMUM KINEMATIC ERROR:       2.0360702 (S)
1


 C=1.01*(RP+RG);             CROSSING ANGLE= 10.0 (M)

 MESHING IS DISCONTINOUS
"""


def test_parses_program_blocks():
    out = parse_output(SAMPLE)
    assert out["g0.misalignment_arcmin"] == 5.0
    assert out["g0.max_kinematic_error_s"] == 2.0360702
    assert out["g0.range_lo_deg"] == -5.5
    assert out["g0.range_hi_deg"] == 3.5
    assert out["g0.ke[-1.0]"] == 0.0495999
    assert out["g0.fee2[-1.0]"] == -0.4999862
    assert out["g0.rp[0.0]"] == 1.0086815
    assert out["g0.fee2[1.0]"] == "NaN"
    assert out["g0.ke[1.0]"] == "Inf"
    assert out["g0.rp[1.0]"] == "OVERFLOW"
    assert out["g0.angle[-9.0]"] == 9.0018505
    assert out["g0.working_range_found"] == 1.0
    assert out["g1.misalignment_arcmin"] == 10.0
    assert out["g1.working_range_found"] == 0.0
    assert "g1.max_kinematic_error_s" not in out


def test_empty_text_gives_empty_dict():
    assert parse_output("") == {}
    assert not any(isinstance(v, float) and math.isnan(v) for v in parse_output(SAMPLE).values())
