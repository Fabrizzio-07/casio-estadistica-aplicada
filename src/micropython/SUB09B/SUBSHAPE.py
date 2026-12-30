"""Shape diagnostics using the documented sample-SD convention."""
import TSOUT


def shape(values):
    skew,kurtosis,se_skew,se_kurt=TSOUT.shape(list(values))
    excess=kurtosis-3
    return {"n":len(values),"skew":skew,"kurtosis":kurtosis,
            "excess":excess,"se_skew":se_skew,"se_excess":se_kurt,
            "skew_band":(skew-2*se_skew,skew+2*se_skew),
            "excess_band":(excess-2*se_kurt,excess+2*se_kurt),
            "compatible":abs(skew)<=2*se_skew and abs(excess)<=2*se_kurt,
            "method":"Descriptivo; s con divisor n-1, momentos centrales / n",
            "p":None,"rows":tuple(values)}
