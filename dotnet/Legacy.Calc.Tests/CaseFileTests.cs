using Legacy.Calc;
using Legacy.Runner;

namespace Legacy.Calc.Tests;

public class CaseFileTests
{
    [Fact]
    public void Anchor_case_reads_as_the_listing_defaults() =>
        Assert.Equal(GearPairInputs.ListingDefaults, TestData.Inputs("anchor_intersecting_5min"));

    [Fact]
    public void Unknown_input_key_is_rejected() =>
        Assert.Throws<InvalidDataException>(() => CaseFile.Parse("""{"id":"x","inputs":{"pn":10.0,"bogus":1}}"""));
}
