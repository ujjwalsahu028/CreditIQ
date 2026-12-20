from fastapi import FastAPI
from pydantic import BaseModel, Field, ConfigDict, model_validator
from runtime import artifact, explain

app = FastAPI(title="CreditIQ | Historical PD demo")


class Profile(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, strict=True)
    limit_bal: int = Field(ge=10000, le=1000000)
    status: int = Field(ge=-2, le=9)
    late_months: int = Field(ge=0, le=6)
    worst: int = Field(ge=-2, le=9)
    utilization: float = Field(ge=-5, le=10)
    mean_utilization_6m: float = Field(ge=-5, le=10)
    payment_ratio: float = Field(ge=0, le=10)
    active_payments: int = Field(ge=0, le=6)

    @model_validator(mode="after")
    def consistent(self):
        if (
            self.status > self.worst
            or (self.worst > 0) != (self.late_months > 0)
            or (self.late_months == 1 and 0 < self.status < self.worst)
            or (self.late_months == 6 and self.status <= 0)
            or (self.active_payments > 0) != (self.payment_ratio > 0)
        ):
            raise ValueError("Inconsistent six-month summary")
        return self


@app.get("/health")
def health():
    return {"model": artifact()["winner"]}


@app.post("/predict")
def predict(profile: Profile):
    b = artifact()
    p, values = explain(b, [getattr(profile, k) for k in b["features"]])
    return dict(
        model=b["winner"],
        pd=p,
        contributions=values,
        scale="base probability" if b["winner"] == "Forest" else "base log odds",
        usage="Historical demonstration only. Contributions precede calibration.",
    )
