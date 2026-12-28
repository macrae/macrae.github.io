---
title: Inverse Modeling COVID-19
slug: inverse-modeling-covid-19
date: 2020-03-31
status: published
wp_id: 95
wp_link: "https://seanmacrae.com/inverse-modeling-covid-19/"
wp_excerpt: "Introduction I have mixed feelings about Data Scientists sharing ad-hoc COVID-19 analyses and models across social media. On the one hand, I’ve seen people fit exponential curves through the data and extrapolate it out a month, giving no consideration to how a virus actually spreads through a population, or people using AutoML (autonomous machine learning) to train models that evaluate well but don’t deliver any […]"
wp_categories: [Data Science]
wp_tags: [COVID-19, Inverse Modeling, MCMC, R, SEIR]
source: wordpress-rest-v2
updated: 2026-12-12
summary: "Fitting an SEIR epidemiological model to case data by inverse modelling, and a deliberate refusal to forecast anything with it."
category: data-science
tags: [covid-19]
disclosure: [summary, prose]
mark: ai-assisted
---

*March 2020. A global pandemic was taking hold, and I was working at Change
Healthcare. This is me working backward from the case counts to the model that
could have produced them.*

## Introduction

I have mixed feelings about data scientists sharing ad-hoc COVID-19 analyses
and models on social media.

On the one hand, I’ve seen people fit exponential curves through the data and
extrapolate them a month out, with no thought for how a virus actually spreads
through a population, and people using AutoML (automated machine learning) to
train models that evaluate well but give no insight anyone can act on.

On the other hand, I’ve come across compelling visualisations and models that
show what [social distancing](https://www.theatlantic.com/family/archive/2020/03/coronavirus-what-does-social-distancing-mean/607927/)
does, like this [simulation by the Washington Post](https://www.washingtonpost.com/graphics/2020/world/corona-simulator/),
or this [article by Christian Hubbs](https://web.archive.org/web/20200319171316/https://towardsdatascience.com/social-distancing-to-slow-the-coronavirus-768292f04296)
that uses an epidemiological model to show the curve flattening.

I wanted to learn how to make sense of this data properly, so while in
quarantine I read up on epidemiological models and applied what I learned to
[Johns Hopkins University’s](https://coronavirus.jhu.edu/) open COVID-19
dataset.

This is for my own edification. I won’t extrapolate any findings or predict
final case or death counts. I’m not an expert in this field and none of this
has been peer reviewed, so please question every bit of it.

## Summary

I fitted an SEIR epidemiological model to the number of active COVID-19 cases
in China over time. Working backward from the curve gives estimates of things
that are hard to measure directly: how many people an infected person meets,
how likely the virus is to pass on, how long a person stays infectious, how
long before an exposed person becomes infectious, and how many people each
case infects.

Using only the count of active cases, the model estimates:

| | Estimate |
|---|---|
| Contacts a day | 5 to 10, depending on the chance of transmission |
| Infectious period | 14 days |
| Latent period (exposed, not yet infectious) | 3.5 days |
| Reproductive number, $R_0$ | 7.1 |

According to the chief epidemiologist of the [Chinese Center for Disease
Control and Prevention](https://www.the-hospitalist.org/hospitalist/article/218769/coronavirus-updates/covid-19-update-transmission-5-or-less-among-close),
early in the epidemic the virus passed to 10% of family members and 1% to 5%
of other close contacts. Taking a chance of transmission between 5% and 10%,
an infected person would need to **come into close contact with between 5 and
10 people a day**.

The **infectious period of 14 days** sits at the upper end of the CDC’s range
of 2 to 14 days for symptoms to appear. That range measures something
different, so this is a loose check at best.

The **latent period of 3.5 days** is a figure I could not find evidence to
support or refute.

The **reproductive number of 7.1** is nearly three times what the CDC
estimated at the time. I haven’t been able to resolve that. Interestingly, a
paper in the [Journal of Travel Medicine](https://academic.oup.com/jtm/advance-article/doi/10.1093/jtm/taaa030/5766334)
put the reproductive number on the Diamond Princess cruise ship, without
interventions, at a whopping 14.8, revised to 1.8 once isolation and
quarantine were counted. I suspect my model is simply more naive than what the
professionals use.

## The SEIR model

SEIR stands for **S**usceptible, **E**xposed, **I**nfectious, **R**ecovered.
The model describes the rates at which people move from being susceptible to
the virus, to exposed, to infectious, and finally to recovered.

<figure class="sm-diagram sm-chart">
<!-- covid:flow -->
<svg viewBox="0 0 640 172" role="img" aria-label="The SEIR model as a flow: Susceptible to Exposed at rate beta, Exposed to Infectious at rate delta, Infectious to Recovered at rate gamma. A dashed arrow back from Recovered to Susceptible, at rate xi, is the SEIRS variant.">
<defs><marker id="cv-tip" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path class="sm-d-tip" d="M0,0 L10,5 L0,10 z"/></marker></defs>
<rect class="sm-d-box" x="0" y="104" width="118" height="54" rx="6"/>
<text x="59" y="136" font-size="15" text-anchor="middle">Susceptible</text>
<line class="sm-d-line" x1="122" y1="131.0" x2="170" y2="131.0" marker-end="url(#cv-tip)"/>
<text class="sm-d-math" x="146" y="121" font-size="19" text-anchor="middle">β</text>
<rect class="sm-d-box" x="174" y="104" width="118" height="54" rx="6"/>
<text x="233" y="136" font-size="15" text-anchor="middle">Exposed</text>
<line class="sm-d-line" x1="296" y1="131.0" x2="344" y2="131.0" marker-end="url(#cv-tip)"/>
<text class="sm-d-math" x="320" y="121" font-size="19" text-anchor="middle">δ</text>
<rect class="sm-d-hot" x="348" y="104" width="118" height="54" rx="6"/>
<text class="sm-d-on-hot" x="407" y="136" font-size="15" text-anchor="middle">Infectious</text>
<line class="sm-d-line" x1="470" y1="131.0" x2="518" y2="131.0" marker-end="url(#cv-tip)"/>
<text class="sm-d-math" x="494" y="121" font-size="19" text-anchor="middle">γ</text>
<rect class="sm-d-box" x="522" y="104" width="118" height="54" rx="6"/>
<text x="581" y="136" font-size="15" text-anchor="middle">Recovered</text>
<path class="sm-d-hidden" d="M581,100 C581,38 59,38 59,96" marker-end="url(#cv-tip)"/>
<text class="sm-d-math" x="320" y="44" font-size="19" text-anchor="middle">ξ</text>
<text class="sm-d-label" x="320" y="74" font-size="12" text-anchor="middle">SEIRS only: immunity wears off</text>
</svg>
</figure>

Three rates move people between the compartments:

- $\beta$, the *transmission rate*
- $\delta$, the *incubation rate*: how quickly an exposed person becomes
  infectious (some texts write $\sigma$ or $\alpha$)
- $\gamma$, the *recovery rate*

Each compartment is a share of the population, so
$S + E + I + R = 1$, and its rate of change is:

$$\frac{dS}{dt} = -\beta S I$$

$$\frac{dE}{dt} = \beta S I - \delta E$$

$$\frac{dI}{dt} = \delta E - \gamma I$$

$$\frac{dR}{dt} = \gamma I$$

To know $S$, $E$, $I$ or $R$ at some time $t$, we solve this set of
differential equations, so the answer also depends on how many people are in
each compartment at the start.

The three rates come from four assumptions about the population and the
virus:

1. the contact rate between people,
2. the chance the virus is transmitted on contact,
3. the infectious period, how long an infected person can pass it on, and
4. the latent period, the time from catching the virus to becoming infectious.

```r
beta  = contact_rate * transmission_probability
gamma = 1 / infectious_period
delta = 1 / latent_period
```

One number falls out of these: $R_0$ (R naught), the *reproductive number*,
the number of people a single infected person goes on to infect. If $R_0$ is
two, each infected person infects about two others before recovering. It is a
measure of how quickly a virus can spread through a population. How to
calculate it depends on the model; for this one it is:

$$R_0 = \frac{\beta}{\gamma}$$

Many of the starting conditions and parameters cannot be measured, and some
are unknowable. The Johns Hopkins data has confirmed cases, but nothing on
susceptible or exposed people, because those can’t be measured in practice.
The infectious period suits a controlled study, so there may be research to
lean on. But the chance of transmission depends on many social and
environmental causes and varies from place to place. Some things we can only
make assumptions about.

## Working backward

The hypothesis I want to test is that the number of infected people in China
over time can be described by an SEIR model. Instead of *working forward* from
assumptions about the starting conditions and parameters, which may be
arbitrary, what if we *worked backward*, finding the starting conditions and
the parameters that best describe the data?

<figure class="sm-diagram sm-chart">
<!-- covid:countries -->
<svg viewBox="0 0 640 340" role="img" aria-label="Active COVID-19 cases from 22 January to 24 March 2020. China rises to a peak of about 58,000 in mid-February and falls to about 5,000; Italy and the United States start late and climb steeply, each past 50,000 by 24 March.">
<line class="sm-d-grid" x1="64" y1="290" x2="564" y2="290"/>
<text class="sm-d-label" x="57" y="294" font-size="12" text-anchor="end">0</text>
<line class="sm-d-grid" x1="64" y1="200" x2="564" y2="200"/>
<text class="sm-d-label" x="57" y="204" font-size="12" text-anchor="end">20K</text>
<line class="sm-d-grid" x1="64" y1="110" x2="564" y2="110"/>
<text class="sm-d-label" x="57" y="114" font-size="12" text-anchor="end">40K</text>
<line class="sm-d-grid" x1="64" y1="20" x2="564" y2="20"/>
<text class="sm-d-label" x="57" y="24" font-size="12" text-anchor="end">60K</text>
<line class="sm-d-grid" x1="144.6" y1="20" x2="144.6" y2="290"/>
<text class="sm-d-label" x="144.6" y="307" font-size="12" text-anchor="middle">1 Feb</text>
<line class="sm-d-grid" x1="257.5" y1="20" x2="257.5" y2="290"/>
<text class="sm-d-label" x="257.5" y="307" font-size="12" text-anchor="middle">15 Feb</text>
<line class="sm-d-grid" x1="378.5" y1="20" x2="378.5" y2="290"/>
<text class="sm-d-label" x="378.5" y="307" font-size="12" text-anchor="middle">1 Mar</text>
<line class="sm-d-grid" x1="491.4" y1="20" x2="491.4" y2="290"/>
<text class="sm-d-label" x="491.4" y="307" font-size="12" text-anchor="middle">15 Mar</text>
<path class="sm-d-series sm-d-c3" d="M64,290 L72.1,290 L80.1,290 L88.2,290 L96.3,290 L104.3,290 L112.4,290 L120.5,290 L128.5,290 L136.6,290 L144.6,290 L152.7,290 L160.8,290 L168.8,290 L176.9,290 L185,290 L193,290 L201.1,290 L209.2,290 L217.2,290 L225.3,290 L233.4,290 L241.4,290 L249.5,290 L257.5,290 L265.6,290 L273.7,290 L281.7,290 L289.8,290 L297.9,290 L305.9,290 L314,290 L322.1,290 L330.1,289.8 L338.2,289.8 L346.3,289.8 L354.3,289.8 L362.4,289.8 L370.5,289.7 L378.5,289.7 L386.6,289.6 L394.6,289.5 L402.7,289.4 L410.8,289.1 L418.8,288.9 L426.9,288.3 L435,287.8 L443,287.5 L451.1,285.8 L459.2,284.4 L467.2,282.8 L475.3,280.5 L483.4,278 L491.4,274.6 L499.5,269.6 L507.5,261.7 L515.6,256 L523.7,229.9 L531.7,205.8 L539.8,177.5 L547.9,142.9 L555.9,96 L564,52.9"/>
<path class="sm-d-series sm-d-c2" d="M64,290 L72.1,290 L80.1,290 L88.2,290 L96.3,290 L104.3,290 L112.4,290 L120.5,290 L128.5,290 L136.6,290 L144.6,290 L152.7,290 L160.8,290 L168.8,290 L176.9,290 L185,290 L193,290 L201.1,290 L209.2,290 L217.2,290 L225.3,290 L233.4,290 L241.4,290 L249.5,290 L257.5,290 L265.6,290 L273.7,290 L281.7,290 L289.8,290 L297.9,290 L305.9,289.9 L314,289.7 L322.1,289.3 L330.1,289 L338.2,288.6 L346.3,288 L354.3,287.3 L362.4,286.3 L370.5,285.3 L378.5,282.9 L386.6,281.7 L394.6,279.8 L402.7,277.8 L410.8,275.2 L418.8,272.4 L426.9,267.2 L435,261.3 L443,254.1 L451.1,250.4 L459.2,242.3 L467.2,242.3 L475.3,222.7 L483.4,210.1 L491.4,197.3 L499.5,186.2 L507.5,172.7 L515.6,160.8 L523.7,140.6 L531.7,116.5 L539.8,97.9 L547.9,80.1 L555.9,61.3 L564,46.9"/>
<path class="sm-d-series sm-d-c1" d="M64,287.7 L72.1,287.3 L80.1,286.1 L88.2,284 L96.3,281.1 L104.3,277.7 L112.4,266.3 L120.5,263.7 L128.5,254.7 L136.6,247.8 L144.6,238.9 L152.7,218.9 L160.8,206 L168.8,189.3 L176.9,174.1 L185,161.9 L193,148.7 L201.1,139.6 L209.2,129.3 L217.2,121.6 L225.3,116.1 L233.4,116.5 L241.4,54.6 L249.5,34.1 L257.5,31.5 L265.6,29 L273.7,28.5 L281.7,29 L289.8,35.6 L297.9,43.3 L305.9,44.3 L314,56.6 L322.1,58.7 L330.1,66.7 L338.2,76.6 L346.3,85.9 L354.3,96.8 L362.4,110.9 L370.5,122.6 L378.5,133 L386.6,144.3 L394.6,155.6 L402.7,166.7 L410.8,176.5 L418.8,183.3 L426.9,190.3 L435,198.5 L443,204.8 L451.1,210.9 L459.2,217.5 L467.2,223.1 L475.3,228.9 L483.4,235.4 L491.4,241.5 L499.5,245.4 L507.5,249.4 L515.6,253.5 L523.7,256.8 L531.7,259.7 L539.8,262.1 L547.9,263.9 L555.9,265.7 L564,267.4"/>
<text class="sm-d-key sm-d-c1" x="572" y="271.4" font-size="13" text-anchor="start">China</text>
<text class="sm-d-key sm-d-c2" x="572" y="46.9" font-size="13" text-anchor="start">Italy</text>
<text class="sm-d-key sm-d-c3" x="572" y="68.9" font-size="13" text-anchor="start">US</text>
<text class="sm-d-label" x="273.7" y="19.5" font-size="12" text-anchor="middle">58,108 on 17 Feb</text>
</svg>
<figcaption>Active cases (confirmed, less recovered and deaths) in the three countries making headlines, 22 January to 24 March 2020.</figcaption>
</figure>

At any given time, different countries sit at different points on the
infection curve. Patient zero was in Wuhan, so it makes sense that the only
complete curve is China’s, where the spread has, *based on available data*,
plateaued. Since the goal is to find the parameters ($\beta$, $\gamma$ and
$\delta$) that fit an infection curve, I limit the analysis to China.

## A library for it

Having formed the hypothesis, I looked at how others have solved similar
problems. I didn’t want to reinvent the wheel, so I searched for things like
“inverse modeling differential equations”, and luckily stumbled on an R
library named [FME](https://cran.r-project.org/web/packages/FME/vignettes/FME.pdf)
that does precisely that. From one of its vignettes:

> Mathematical simulation models are commonly applied to analyze experimental
> or environmental data and eventually to acquire predictive capabilities.
> Typically these models depend on poorly defined, unmeasurable parameters
> that need to be given a value. Fitting a model to data, so-called inverse
> modeling, is often the sole way of finding reasonable values for these
> parameters. There are many challenges involved in inverse model
> applications, e.g., the existence of non-identifiable parameters, the
> estimation of parameter uncertainties, and the quantification of the
> implications of these uncertainties on model predictions.

Well, that’s what I want to do. Perfect! Time to blow the dust off my RStudio
install and start modelling.

## The model in R

The first step is an SEIR function that matches the model above.

```r
SEIR <- function (pars, S_0 = 120000, E_0 = 3000, I_0 = 500, R_0 = 0) {

  derivs <- function (time, y, pars) {
    with (as.list(c(pars, y)), {
      dS <- (-beta * S * I)
      dE <- (beta * S * I) - (delta * E)
      dI <- (delta * E) - (gamma * I)
      dR <- (gamma * I)

      return(list(c(dS, dE, dI, dR), infected = I * N))
    })
  }

  # total population
  N <- S_0 + E_0 + I_0 + R_0

  # initial conditions, as shares of the population
  y <- c(S = S_0/N, E = E_0/N, I = I_0/N, R = R_0/N)

  times <- seq(0, 62, by = 1)
  out <- ode(y = y, parms = pars, times = times, func = derivs)

  as.data.frame(out)
}
```

`SEIR` takes the starting numbers `S_0`, `E_0`, `I_0` and `R_0`, and
`derivs` holds the derivatives of $S$, $E$, $I$ and $R$ with respect to time.
The `ode` function (“ordinary differential equation”, from the deSolve
package) does the heavy lifting. It takes the starting state `y`, the
derivatives, the parameters ($\beta$, $\gamma$, $\delta$) and a sequence of
times, solves the equations, and returns the share in each compartment on
each of the 63 days.

## Fitting the parameters with FME

The optimiser needs somewhere to start, so we set parameters from any
reasonable assumptions. They are only a starting point and matter little.

```r
# population and virus assumptions
contact_rate = 10                     # contacts per day
transmission_probability = 0.10       # chance of transmission per contact
infectious_period = 5                 # days
latent_period = 2                     # days

beta_value  = contact_rate * transmission_probability   # transmission rate
gamma_value = 1 / infectious_period                     # recovery rate
delta_value = 1 / latent_period                         # incubation rate

pars = c(beta = beta_value, gamma = gamma_value, delta = delta_value)
```

Next, the cost function relating the parameters to the model’s error. FME’s
`modCost` computes the residuals against the observed cases each time the
optimiser tries a new set.

```r
SEIRcost <- function(pars) {
  out <- SEIR(pars = pars)
  return(modCost(model = out, obs = ChinaInfected, err = "sd"))
}

# fit on the log scale, so the rates stay positive
SEIRcost2 <- function(lpars) SEIRcost(exp(lpars))
```

`modFit` does sophisticated optimisation under the hood; the FME vignettes
explain it well if you’re interested. Luckily for me, the call is as simple
as:

```r
Fit <- modFit(f = SEIRcost2, p = log(pars))
```

And that’s it. That is all the code needed to work backward to the SEIR
parameters that best fit China’s infection curve: `modFit` adjusts $\beta$,
$\gamma$ and $\delta$ to minimise the error between the model and these 63
days of data:

<figure class="sm-diagram sm-chart">
<!-- covid:china -->
<svg viewBox="0 0 640 326" role="img" aria-label="Active cases in China by day, 63 points, rising from 503 on 22 January to a peak of 58,108 on day 26, then falling to 5,030 by 24 March.">
<line class="sm-d-grid" x1="64" y1="280" x2="604" y2="280"/>
<text class="sm-d-label" x="57" y="284" font-size="12" text-anchor="end">0</text>
<line class="sm-d-grid" x1="64" y1="193.3" x2="604" y2="193.3"/>
<text class="sm-d-label" x="57" y="197.3" font-size="12" text-anchor="end">20K</text>
<line class="sm-d-grid" x1="64" y1="106.7" x2="604" y2="106.7"/>
<text class="sm-d-label" x="57" y="110.7" font-size="12" text-anchor="end">40K</text>
<line class="sm-d-grid" x1="64" y1="20" x2="604" y2="20"/>
<text class="sm-d-label" x="57" y="24" font-size="12" text-anchor="end">60K</text>
<line class="sm-d-grid" x1="64" y1="20" x2="64" y2="280"/>
<text class="sm-d-label" x="64" y="297" font-size="12" text-anchor="middle">0</text>
<line class="sm-d-grid" x1="151.1" y1="20" x2="151.1" y2="280"/>
<text class="sm-d-label" x="151.1" y="297" font-size="12" text-anchor="middle">10</text>
<line class="sm-d-grid" x1="238.2" y1="20" x2="238.2" y2="280"/>
<text class="sm-d-label" x="238.2" y="297" font-size="12" text-anchor="middle">20</text>
<line class="sm-d-grid" x1="325.3" y1="20" x2="325.3" y2="280"/>
<text class="sm-d-label" x="325.3" y="297" font-size="12" text-anchor="middle">30</text>
<line class="sm-d-grid" x1="412.4" y1="20" x2="412.4" y2="280"/>
<text class="sm-d-label" x="412.4" y="297" font-size="12" text-anchor="middle">40</text>
<line class="sm-d-grid" x1="499.5" y1="20" x2="499.5" y2="280"/>
<text class="sm-d-label" x="499.5" y="297" font-size="12" text-anchor="middle">50</text>
<line class="sm-d-grid" x1="586.6" y1="20" x2="586.6" y2="280"/>
<text class="sm-d-label" x="586.6" y="297" font-size="12" text-anchor="middle">60</text>
<g class="sm-d-obs"><circle cx="64" cy="277.8" r="3"/><circle cx="72.7" cy="277.4" r="3"/><circle cx="81.4" cy="276.3" r="3"/><circle cx="90.1" cy="274.3" r="3"/><circle cx="98.8" cy="271.5" r="3"/><circle cx="107.5" cy="268.1" r="3"/><circle cx="116.3" cy="257.1" r="3"/><circle cx="125" cy="254.7" r="3"/><circle cx="133.7" cy="246" r="3"/><circle cx="142.4" cy="239.4" r="3"/><circle cx="151.1" cy="230.8" r="3"/><circle cx="159.8" cy="211.5" r="3"/><circle cx="168.5" cy="199.1" r="3"/><circle cx="177.2" cy="183.1" r="3"/><circle cx="185.9" cy="168.4" r="3"/><circle cx="194.6" cy="156.6" r="3"/><circle cx="203.4" cy="144" r="3"/><circle cx="212.1" cy="135.2" r="3"/><circle cx="220.8" cy="125.3" r="3"/><circle cx="229.5" cy="117.8" r="3"/><circle cx="238.2" cy="112.6" r="3"/><circle cx="246.9" cy="112.9" r="3"/><circle cx="255.6" cy="53.3" r="3"/><circle cx="264.3" cy="33.6" r="3"/><circle cx="273" cy="31" r="3"/><circle cx="281.7" cy="28.7" r="3"/><circle cx="290.5" cy="28.2" r="3"/><circle cx="299.2" cy="28.7" r="3"/><circle cx="307.9" cy="35" r="3"/><circle cx="316.6" cy="42.4" r="3"/><circle cx="325.3" cy="43.4" r="3"/><circle cx="334" cy="55.3" r="3"/><circle cx="342.7" cy="57.3" r="3"/><circle cx="351.4" cy="64.9" r="3"/><circle cx="360.1" cy="74.5" r="3"/><circle cx="368.8" cy="83.4" r="3"/><circle cx="377.5" cy="94" r="3"/><circle cx="386.3" cy="107.5" r="3"/><circle cx="395" cy="118.8" r="3"/><circle cx="403.7" cy="128.8" r="3"/><circle cx="412.4" cy="139.7" r="3"/><circle cx="421.1" cy="150.6" r="3"/><circle cx="429.8" cy="161.3" r="3"/><circle cx="438.5" cy="170.7" r="3"/><circle cx="447.2" cy="177.3" r="3"/><circle cx="455.9" cy="184" r="3"/><circle cx="464.6" cy="191.9" r="3"/><circle cx="473.4" cy="198" r="3"/><circle cx="482.1" cy="203.9" r="3"/><circle cx="490.8" cy="210.2" r="3"/><circle cx="499.5" cy="215.6" r="3"/><circle cx="508.2" cy="221.2" r="3"/><circle cx="516.9" cy="227.5" r="3"/><circle cx="525.6" cy="233.3" r="3"/><circle cx="534.3" cy="237.1" r="3"/><circle cx="543" cy="240.9" r="3"/><circle cx="551.7" cy="244.9" r="3"/><circle cx="560.5" cy="248.1" r="3"/><circle cx="569.2" cy="250.8" r="3"/><circle cx="577.9" cy="253.2" r="3"/><circle cx="586.6" cy="254.9" r="3"/><circle cx="595.3" cy="256.6" r="3"/><circle cx="604" cy="258.2" r="3"/></g>
<text class="sm-d-label" x="334" y="318" font-size="12" text-anchor="middle">Days since 22 January 2020</text>
</svg>
<figcaption>Active cases in China, one point a day from 22 January 2020: the series the model is fitted to.</figcaption>
</figure>

So how well does an SEIR model describe China’s curve? The chart compares the
curve from the starting guess with the curve after fitting. The fitted curve
describes the data well: a little low at the peak (55,925 against 58,108)
and a little high in the tail.

<figure class="sm-diagram sm-chart">
<!-- covid:fitted -->
<svg viewBox="0 0 640 326" role="img" aria-label="Active cases in China as points, the SEIR curve from the starting guess (peaking near 41,000 on day 14, far too early) and the fitted curve, which follows the points: a little low at the peak, a little high in the tail.">
<line class="sm-d-grid" x1="64" y1="280" x2="564" y2="280"/>
<text class="sm-d-label" x="57" y="284" font-size="12" text-anchor="end">0</text>
<line class="sm-d-grid" x1="64" y1="193.3" x2="564" y2="193.3"/>
<text class="sm-d-label" x="57" y="197.3" font-size="12" text-anchor="end">20K</text>
<line class="sm-d-grid" x1="64" y1="106.7" x2="564" y2="106.7"/>
<text class="sm-d-label" x="57" y="110.7" font-size="12" text-anchor="end">40K</text>
<line class="sm-d-grid" x1="64" y1="20" x2="564" y2="20"/>
<text class="sm-d-label" x="57" y="24" font-size="12" text-anchor="end">60K</text>
<line class="sm-d-grid" x1="64" y1="20" x2="64" y2="280"/>
<text class="sm-d-label" x="64" y="297" font-size="12" text-anchor="middle">0</text>
<line class="sm-d-grid" x1="144.6" y1="20" x2="144.6" y2="280"/>
<text class="sm-d-label" x="144.6" y="297" font-size="12" text-anchor="middle">10</text>
<line class="sm-d-grid" x1="225.3" y1="20" x2="225.3" y2="280"/>
<text class="sm-d-label" x="225.3" y="297" font-size="12" text-anchor="middle">20</text>
<line class="sm-d-grid" x1="305.9" y1="20" x2="305.9" y2="280"/>
<text class="sm-d-label" x="305.9" y="297" font-size="12" text-anchor="middle">30</text>
<line class="sm-d-grid" x1="386.6" y1="20" x2="386.6" y2="280"/>
<text class="sm-d-label" x="386.6" y="297" font-size="12" text-anchor="middle">40</text>
<line class="sm-d-grid" x1="467.2" y1="20" x2="467.2" y2="280"/>
<text class="sm-d-label" x="467.2" y="297" font-size="12" text-anchor="middle">50</text>
<line class="sm-d-grid" x1="547.9" y1="20" x2="547.9" y2="280"/>
<text class="sm-d-label" x="547.9" y="297" font-size="12" text-anchor="middle">60</text>
<path class="sm-d-series sm-d-c3 sm-d-dash" d="M64,277.8 L72.1,272.8 L80.1,268.3 L88.2,262.9 L96.3,255.7 L104.3,245.9 L112.4,233.1 L120.5,216.9 L128.5,197.5 L136.6,175.6 L144.6,153.1 L152.7,132.3 L160.8,115.9 L168.8,105.5 L176.9,102.1 L185,105.3 L193,113.7 L201.1,125.9 L209.2,140.4 L217.2,155.6 L225.3,170.8 L233.4,185.3 L241.4,198.6 L249.5,210.5 L257.5,221 L265.6,230.2 L273.7,238.1 L281.7,244.9 L289.8,250.6 L297.9,255.5 L305.9,259.6 L314,263 L322.1,265.8 L330.1,268.2 L338.2,270.2 L346.3,271.9 L354.3,273.3 L362.4,274.4 L370.5,275.4 L378.5,276.2 L386.6,276.8 L394.6,277.4 L402.7,277.8 L410.8,278.2 L418.8,278.5 L426.9,278.8 L435,279 L443,279.2 L451.1,279.3 L459.2,279.4 L467.2,279.5 L475.3,279.6 L483.4,279.7 L491.4,279.7 L499.5,279.8 L507.5,279.8 L515.6,279.8 L523.7,279.9 L531.7,279.9 L539.8,279.9 L547.9,279.9 L555.9,279.9 L564,280"/>
<path class="sm-d-series sm-d-c1" d="M64,277.8 L72.1,274.6 L80.1,271.8 L88.2,269.1 L96.3,266 L104.3,262.5 L112.4,258.4 L120.5,253.4 L128.5,247.5 L136.6,240.4 L144.6,232.1 L152.7,222.4 L160.8,211.2 L168.8,198.5 L176.9,184.3 L185,168.8 L193,152.3 L201.1,135.1 L209.2,117.9 L217.2,101.1 L225.3,85.4 L233.4,71.4 L241.4,59.5 L249.5,50 L257.5,43.2 L265.6,39.2 L273.7,37.7 L281.7,38.6 L289.8,41.6 L297.9,46.4 L305.9,52.7 L314,60.1 L322.1,68.4 L330.1,77.3 L338.2,86.6 L346.3,96.1 L354.3,105.6 L362.4,115 L370.5,124.3 L378.5,133.3 L386.6,142 L394.6,150.3 L402.7,158.3 L410.8,165.9 L418.8,173.1 L426.9,179.9 L435,186.3 L443,192.4 L451.1,198.1 L459.2,203.5 L467.2,208.5 L475.3,213.3 L483.4,217.7 L491.4,221.9 L499.5,225.7 L507.5,229.4 L515.6,232.8 L523.7,235.9 L531.7,238.9 L539.8,241.7 L547.9,244.2 L555.9,246.7 L564,248.9"/>
<g class="sm-d-obs"><circle cx="64" cy="277.8" r="3"/><circle cx="72.1" cy="277.4" r="3"/><circle cx="80.1" cy="276.3" r="3"/><circle cx="88.2" cy="274.3" r="3"/><circle cx="96.3" cy="271.5" r="3"/><circle cx="104.3" cy="268.1" r="3"/><circle cx="112.4" cy="257.1" r="3"/><circle cx="120.5" cy="254.7" r="3"/><circle cx="128.5" cy="246" r="3"/><circle cx="136.6" cy="239.4" r="3"/><circle cx="144.6" cy="230.8" r="3"/><circle cx="152.7" cy="211.5" r="3"/><circle cx="160.8" cy="199.1" r="3"/><circle cx="168.8" cy="183.1" r="3"/><circle cx="176.9" cy="168.4" r="3"/><circle cx="185" cy="156.6" r="3"/><circle cx="193" cy="144" r="3"/><circle cx="201.1" cy="135.2" r="3"/><circle cx="209.2" cy="125.3" r="3"/><circle cx="217.2" cy="117.8" r="3"/><circle cx="225.3" cy="112.6" r="3"/><circle cx="233.4" cy="112.9" r="3"/><circle cx="241.4" cy="53.3" r="3"/><circle cx="249.5" cy="33.6" r="3"/><circle cx="257.5" cy="31" r="3"/><circle cx="265.6" cy="28.7" r="3"/><circle cx="273.7" cy="28.2" r="3"/><circle cx="281.7" cy="28.7" r="3"/><circle cx="289.8" cy="35" r="3"/><circle cx="297.9" cy="42.4" r="3"/><circle cx="305.9" cy="43.4" r="3"/><circle cx="314" cy="55.3" r="3"/><circle cx="322.1" cy="57.3" r="3"/><circle cx="330.1" cy="64.9" r="3"/><circle cx="338.2" cy="74.5" r="3"/><circle cx="346.3" cy="83.4" r="3"/><circle cx="354.3" cy="94" r="3"/><circle cx="362.4" cy="107.5" r="3"/><circle cx="370.5" cy="118.8" r="3"/><circle cx="378.5" cy="128.8" r="3"/><circle cx="386.6" cy="139.7" r="3"/><circle cx="394.6" cy="150.6" r="3"/><circle cx="402.7" cy="161.3" r="3"/><circle cx="410.8" cy="170.7" r="3"/><circle cx="418.8" cy="177.3" r="3"/><circle cx="426.9" cy="184" r="3"/><circle cx="435" cy="191.9" r="3"/><circle cx="443" cy="198" r="3"/><circle cx="451.1" cy="203.9" r="3"/><circle cx="459.2" cy="210.2" r="3"/><circle cx="467.2" cy="215.6" r="3"/><circle cx="475.3" cy="221.2" r="3"/><circle cx="483.4" cy="227.5" r="3"/><circle cx="491.4" cy="233.3" r="3"/><circle cx="499.5" cy="237.1" r="3"/><circle cx="507.5" cy="240.9" r="3"/><circle cx="515.6" cy="244.9" r="3"/><circle cx="523.7" cy="248.1" r="3"/><circle cx="531.7" cy="250.8" r="3"/><circle cx="539.8" cy="253.2" r="3"/><circle cx="547.9" cy="254.9" r="3"/><circle cx="555.9" cy="256.6" r="3"/><circle cx="564" cy="258.2" r="3"/></g>
<text class="sm-d-key sm-d-c3" x="168.9" y="94.1" font-size="13" text-anchor="end">Starting guess</text>
<text class="sm-d-key sm-d-c1" x="572" y="252.9" font-size="13" text-anchor="start">Fitted</text>
<text class="sm-d-label" x="572" y="278.2" font-size="13" text-anchor="start">Reported</text>
<text class="sm-d-label" x="314" y="318" font-size="12" text-anchor="middle">Days since 22 January 2020</text>
</svg>
<figcaption>The starting guess peaks two weeks early; the fitted model follows the reported cases.</figcaption>
</figure>

```r
round(exp(coef(Fit)), 5)

   beta   gamma   delta
0.50510 0.07098 0.28953
```

Those are the values of $\beta$, $\gamma$ and $\delta$ that give the best SEIR
model of China’s confirmed COVID-19 cases.

## What the parameters say

With the best parameters found, we can reason about assumptions we would
otherwise have set by some mix of research, intuition and good old-fashioned
guessing.

**Beta.** $\beta$ is the transmission rate: the contact rate between people
times the chance the virus passes from an infected person to a susceptible
one on contact. With $\beta = 0.505$, every pair of contact rate and chance of
transmission whose product is 0.505 fits the data equally well. The chart
shows that tradeoff between two things that are very hard to measure in
practice.

<figure class="sm-diagram sm-chart">
<!-- covid:force -->
<svg viewBox="0 0 640 318" role="img" aria-label="Contacts a day against the chance of transmission per contact, for the fitted beta of 0.505: their product is fixed, so the curve is a hyperbola. At 5% it takes 10.1 contacts a day; at 10%, 5.1.">
<line class="sm-d-grid" x1="64" y1="270" x2="604" y2="270"/>
<text class="sm-d-label" x="57" y="274" font-size="12" text-anchor="end">0</text>
<line class="sm-d-grid" x1="64" y1="213.2" x2="604" y2="213.2"/>
<text class="sm-d-label" x="57" y="217.2" font-size="12" text-anchor="end">2.5</text>
<line class="sm-d-grid" x1="64" y1="156.4" x2="604" y2="156.4"/>
<text class="sm-d-label" x="57" y="160.4" font-size="12" text-anchor="end">5</text>
<line class="sm-d-grid" x1="64" y1="99.5" x2="604" y2="99.5"/>
<text class="sm-d-label" x="57" y="103.5" font-size="12" text-anchor="end">7.5</text>
<line class="sm-d-grid" x1="64" y1="42.7" x2="604" y2="42.7"/>
<text class="sm-d-label" x="57" y="46.7" font-size="12" text-anchor="end">10</text>
<line class="sm-d-grid" x1="64" y1="20" x2="64" y2="270"/>
<text class="sm-d-label" x="64" y="287" font-size="12" text-anchor="middle">0%</text>
<line class="sm-d-grid" x1="199" y1="20" x2="199" y2="270"/>
<text class="sm-d-label" x="199" y="287" font-size="12" text-anchor="middle">25%</text>
<line class="sm-d-grid" x1="334" y1="20" x2="334" y2="270"/>
<text class="sm-d-label" x="334" y="287" font-size="12" text-anchor="middle">50%</text>
<line class="sm-d-grid" x1="469" y1="20" x2="469" y2="270"/>
<text class="sm-d-label" x="469" y="287" font-size="12" text-anchor="middle">75%</text>
<line class="sm-d-grid" x1="604" y1="20" x2="604" y2="270"/>
<text class="sm-d-label" x="604" y="287" font-size="12" text-anchor="middle">100%</text>
<path class="sm-d-shade" d="M91,20 L118,20 L118,270 L91,270Z"/>
<path class="sm-d-series sm-d-c3 sm-d-thin" d="M88.3,14.9 L91,40.4 L93.7,61.3 L96.4,78.7 L99.1,93.4 L101.8,106 L104.5,116.9 L107.2,126.5 L109.9,134.9 L112.6,142.5 L115.3,149.2 L118,155.2 L120.7,160.7 L123.4,165.6 L126.1,170.2 L128.8,174.3 L131.5,178.2 L134.2,181.7 L136.9,185 L139.6,188 L142.3,190.8 L145,193.5 L147.7,195.9 L150.4,198.3 L153.1,200.4 L155.8,202.5 L158.5,204.4 L161.2,206.2 L163.9,207.9 L166.6,209.6 L169.3,211.1 L172,212.6 L174.7,214 L177.4,215.3 L180.1,216.6 L182.8,217.8 L185.5,219 L188.2,220.1 L190.9,221.2 L193.6,222.2 L196.3,223.1 L199,224.1 L201.7,225 L204.4,225.8 L207.1,226.7 L209.8,227.5 L212.5,228.3 L215.2,229 L217.9,229.7 L220.6,230.4 L223.3,231.1 L226,231.7 L228.7,232.4 L231.4,233 L234.1,233.6 L236.8,234.1 L239.5,234.7 L242.2,235.2 L244.9,235.7 L247.6,236.2 L250.3,236.7 L253,237.2 L255.7,237.7 L258.4,238.1 L261.1,238.5 L263.8,239 L266.5,239.4 L269.2,239.8 L271.9,240.2 L274.6,240.6 L277.3,240.9 L280,241.3 L282.7,241.7 L285.4,242 L288.1,242.3 L290.8,242.7 L293.5,243 L296.2,243.3 L298.9,243.6 L301.6,243.9 L304.3,244.2 L307,244.5 L309.7,244.8 L312.4,245 L315.1,245.3 L317.8,245.6 L320.5,245.8 L323.2,246.1 L325.9,246.3 L328.6,246.6 L331.3,246.8 L334,247 L336.7,247.3 L339.4,247.5 L342.1,247.7 L344.8,247.9 L347.5,248.1 L350.2,248.3 L352.9,248.5 L355.6,248.7 L358.3,248.9 L361,249.1 L363.7,249.3 L366.4,249.5 L369.1,249.7 L371.8,249.9 L374.5,250 L377.2,250.2 L379.9,250.4 L382.6,250.5 L385.3,250.7 L388,250.9 L390.7,251 L393.4,251.2 L396.1,251.3 L398.8,251.5 L401.5,251.6 L404.2,251.8 L406.9,251.9 L409.6,252.1 L412.3,252.2 L415,252.3 L417.7,252.5 L420.4,252.6 L423.1,252.7 L425.8,252.9 L428.5,253 L431.2,253.1 L433.9,253.2 L436.6,253.4 L439.3,253.5 L442,253.6 L444.7,253.7 L447.4,253.8 L450.1,253.9 L452.8,254.1 L455.5,254.2 L458.2,254.3 L460.9,254.4 L463.6,254.5 L466.3,254.6 L469,254.7 L471.7,254.8 L474.4,254.9 L477.1,255 L479.8,255.1 L482.5,255.2 L485.2,255.3 L487.9,255.4 L490.6,255.5 L493.3,255.6 L496,255.7 L498.7,255.7 L501.4,255.8 L504.1,255.9 L506.8,256 L509.5,256.1 L512.2,256.2 L514.9,256.3 L517.6,256.3 L520.3,256.4 L523,256.5 L525.7,256.6 L528.4,256.7 L531.1,256.7 L533.8,256.8 L536.5,256.9 L539.2,257 L541.9,257 L544.6,257.1 L547.3,257.2 L550,257.2 L552.7,257.3 L555.4,257.4 L558.1,257.5 L560.8,257.5 L563.5,257.6 L566.2,257.7 L568.9,257.7 L571.6,257.8 L574.3,257.9 L577,257.9 L579.7,258 L582.4,258 L585.1,258.1 L587.8,258.2 L590.5,258.2 L593.2,258.3 L595.9,258.3 L598.6,258.4 L601.3,258.5 L604,258.5"/>
<g class="sm-d-obs"><circle cx="91" cy="40.4" r="3"/><circle cx="118" cy="155.2" r="3"/><circle cx="145" cy="193.5" r="3"/><circle cx="172" cy="212.6" r="3"/><circle cx="199" cy="224.1" r="3"/><circle cx="226" cy="231.7" r="3"/><circle cx="253" cy="237.2" r="3"/><circle cx="280" cy="241.3" r="3"/><circle cx="307" cy="244.5" r="3"/><circle cx="334" cy="247" r="3"/><circle cx="361" cy="249.1" r="3"/><circle cx="388" cy="250.9" r="3"/><circle cx="415" cy="252.3" r="3"/><circle cx="442" cy="253.6" r="3"/><circle cx="469" cy="254.7" r="3"/><circle cx="496" cy="255.7" r="3"/><circle cx="523" cy="256.5" r="3"/><circle cx="550" cy="257.2" r="3"/><circle cx="577" cy="257.9" r="3"/><circle cx="604" cy="258.5" r="3"/></g>
<g class="sm-d-dot-hot"><circle cx="91" cy="40.4" r="3.6"/></g>
<text class="sm-d-key sm-d-c1" x="100" y="44.4" font-size="13" text-anchor="start">10.1 contacts a day at 5%</text>
<g class="sm-d-dot-hot"><circle cx="118" cy="155.2" r="3.6"/></g>
<text class="sm-d-key sm-d-c1" x="127" y="159.2" font-size="13" text-anchor="start">5.1 contacts a day at 10%</text>
<text class="sm-d-label" x="334" y="308" font-size="12" text-anchor="middle">Chance of passing the virus on, per contact</text>
<text class="sm-d-label" x="18" y="145" font-size="12" text-anchor="middle" transform="rotate(-90 18 145)">Contacts a day</text>
</svg>
<figcaption>At a 5% chance of transmission, about 1 in 20 contacts, the average person would need about ten contacts a day to produce China’s curve.</figcaption>
</figure>

**Gamma.** The recovery rate is $\gamma = 1 / \text{infectious period}$.
With $\gamma = 0.071$, an infected person is contagious for about 14 days.

**Delta.** The incubation rate is $\delta = 1 / \text{latent period}$. With
$\delta = 0.290$, a person who catches the virus becomes infectious about 3.5
days later.

**Reproductive number.** With $\beta = 0.505$ and $\gamma = 0.071$,
$R_0 = 7.1$, nearly three times what most health organisations and
researchers estimated.

## How sensitive is the curve to each parameter?

FME’s `sensFun` measures how much the model’s output (here, the number
infected) changes with each parameter over time. Ranking the parameters by
the size of their effect shows which ones matter at each point in the
epidemic. I ran it at the starting guess ($\beta = 1$, $\gamma = 0.2$,
$\delta = 0.5$), whose curve peaks on day 14, so the shape below follows that
curve rather than the fitted one.

<figure class="sm-diagram sm-chart">
<!-- covid:sensitivity -->
<svg viewBox="0 0 640 336" role="img" aria-label="Relative sensitivity of the infected count to each parameter over 62 days, at the starting guess. Delta leads for the first days, beta overtakes and peaks near 1.7 on day 9; after the peak all three turn negative, and by day 62 gamma is the largest at -6.3, beta -3.7, delta -1.7.">
<line class="sm-d-grid" x1="64" y1="260" x2="564" y2="260"/>
<text class="sm-d-label" x="57" y="264" font-size="12" text-anchor="end">−6</text>
<line class="sm-d-grid" x1="64" y1="200" x2="564" y2="200"/>
<text class="sm-d-label" x="57" y="204" font-size="12" text-anchor="end">−4</text>
<line class="sm-d-grid" x1="64" y1="140" x2="564" y2="140"/>
<text class="sm-d-label" x="57" y="144" font-size="12" text-anchor="end">−2</text>
<line class="sm-d-grid" x1="64" y1="80" x2="564" y2="80"/>
<text class="sm-d-label" x="57" y="84" font-size="12" text-anchor="end">0</text>
<line class="sm-d-grid" x1="64" y1="20" x2="564" y2="20"/>
<text class="sm-d-label" x="57" y="24" font-size="12" text-anchor="end">2</text>
<line class="sm-d-grid" x1="64" y1="20" x2="64" y2="290"/>
<text class="sm-d-label" x="64" y="307" font-size="12" text-anchor="middle">0</text>
<line class="sm-d-grid" x1="144.6" y1="20" x2="144.6" y2="290"/>
<text class="sm-d-label" x="144.6" y="307" font-size="12" text-anchor="middle">10</text>
<line class="sm-d-grid" x1="225.3" y1="20" x2="225.3" y2="290"/>
<text class="sm-d-label" x="225.3" y="307" font-size="12" text-anchor="middle">20</text>
<line class="sm-d-grid" x1="305.9" y1="20" x2="305.9" y2="290"/>
<text class="sm-d-label" x="305.9" y="307" font-size="12" text-anchor="middle">30</text>
<line class="sm-d-grid" x1="386.6" y1="20" x2="386.6" y2="290"/>
<text class="sm-d-label" x="386.6" y="307" font-size="12" text-anchor="middle">40</text>
<line class="sm-d-grid" x1="467.2" y1="20" x2="467.2" y2="290"/>
<text class="sm-d-label" x="467.2" y="307" font-size="12" text-anchor="middle">50</text>
<line class="sm-d-grid" x1="547.9" y1="20" x2="547.9" y2="290"/>
<text class="sm-d-label" x="547.9" y="307" font-size="12" text-anchor="middle">60</text>
<line class="sm-d-zero" x1="64" y1="80" x2="564" y2="80"/>
<path class="sm-d-series sm-d-c3" d="M64,80 L72.1,83.9 L80.1,87.4 L88.2,90.9 L96.3,94.4 L104.3,97.8 L112.4,101 L120.5,103.8 L128.5,106.1 L136.6,107.8 L144.6,108.7 L152.7,109 L160.8,108.7 L168.8,108.1 L176.9,107.4 L185,106.7 L193,106.4 L201.1,106.4 L209.2,106.9 L217.2,107.8 L225.3,109.1 L233.4,110.8 L241.4,112.8 L249.5,115.1 L257.5,117.8 L265.6,120.7 L273.7,123.7 L281.7,127 L289.8,130.4 L297.9,133.9 L305.9,137.6 L314,141.3 L322.1,145.2 L330.1,149 L338.2,153 L346.3,157 L354.3,161 L362.4,165 L370.5,169.1 L378.5,173.2 L386.6,177.3 L394.6,181.4 L402.7,185.6 L410.8,189.7 L418.8,193.8 L426.9,198 L435,202.2 L443,206.3 L451.1,210.5 L459.2,214.7 L467.2,218.8 L475.3,223 L483.4,227.2 L491.4,231.3 L499.5,235.5 L507.5,239.7 L515.6,243.9 L523.7,248 L531.7,252.2 L539.8,256.4 L547.9,260.5 L555.9,264.7 L564,268.9"/>
<path class="sm-d-series sm-d-c2" d="M64,80 L72.1,61 L80.1,58.3 L88.2,55.2 L96.3,52 L104.3,49 L112.4,46.6 L120.5,45.1 L128.5,44.9 L136.6,46.1 L144.6,48.9 L152.7,53 L160.8,58.3 L168.8,64.3 L176.9,70.7 L185,77 L193,82.9 L201.1,88.5 L209.2,93.5 L217.2,97.9 L225.3,101.8 L233.4,105.3 L241.4,108.3 L249.5,110.9 L257.5,113.1 L265.6,115.1 L273.7,116.8 L281.7,118.2 L289.8,119.5 L297.9,120.6 L305.9,121.5 L314,122.3 L322.1,123 L330.1,123.7 L338.2,124.2 L346.3,124.7 L354.3,125.1 L362.4,125.5 L370.5,125.9 L378.5,126.2 L386.6,126.6 L394.6,126.8 L402.7,127.1 L410.8,127.4 L418.8,127.6 L426.9,127.9 L435,128.1 L443,128.3 L451.1,128.5 L459.2,128.7 L467.2,129 L475.3,129.2 L483.4,129.4 L491.4,129.6 L499.5,129.8 L507.5,130 L515.6,130.2 L523.7,130.4 L531.7,130.6 L539.8,130.8 L547.9,131 L555.9,131.1 L564,131.3"/>
<path class="sm-d-series sm-d-c1" d="M64,80 L72.1,76.6 L80.1,69.6 L88.2,61.1 L96.3,52.3 L104.3,44 L112.4,36.9 L120.5,31.4 L128.5,28.3 L136.6,27.8 L144.6,30.2 L152.7,35.5 L160.8,43.1 L168.8,52.2 L176.9,62 L185,71.9 L193,81.3 L201.1,90 L209.2,97.8 L217.2,104.8 L225.3,111 L233.4,116.5 L241.4,121.3 L249.5,125.5 L257.5,129.3 L265.6,132.7 L273.7,135.7 L281.7,138.5 L289.8,141 L297.9,143.3 L305.9,145.4 L314,147.5 L322.1,149.3 L330.1,151.1 L338.2,152.9 L346.3,154.5 L354.3,156.1 L362.4,157.6 L370.5,159.1 L378.5,160.6 L386.6,162 L394.6,163.5 L402.7,164.9 L410.8,166.3 L418.8,167.6 L426.9,169 L435,170.3 L443,171.7 L451.1,173 L459.2,174.4 L467.2,175.7 L475.3,177 L483.4,178.3 L491.4,179.7 L499.5,181 L507.5,182.3 L515.6,183.6 L523.7,184.9 L531.7,186.2 L539.8,187.5 L547.9,188.9 L555.9,190.2 L564,191.5"/>
<text class="sm-d-key sm-d-c1 sm-d-math" x="572" y="196.5" font-size="15" text-anchor="start">β −3.7</text>
<text class="sm-d-key sm-d-c2 sm-d-math" x="572" y="136.3" font-size="15" text-anchor="start">δ −1.7</text>
<text class="sm-d-key sm-d-c3 sm-d-math" x="572" y="273.9" font-size="15" text-anchor="start">γ −6.3</text>
<text class="sm-d-label" x="314" y="328" font-size="12" text-anchor="middle">Days since 22 January 2020</text>
</svg>
<figcaption>Relative sensitivity of the number infected to each parameter, at the starting guess: the percentage change in the infected count for a 1% change in the parameter.</figcaption>
</figure>

For the first few days the incubation rate, $\delta$, has the biggest effect
on the spread. That makes sense: it controls the delay between catching the
virus and passing it on.

Shortly after, $\beta$, the transmission rate, overtakes $\delta$. That makes
sense too: it is, after all, the rate at which the virus is transmitted.

In this simple model, recovered people never become susceptible again. Once
the curve peaks, the pool of people who can still be exposed only shrinks, and
both $\delta$ and $\beta$ turn negative: speeding up infection then only
brings the end sooner.

The recovery rate, $\gamma$, matters least in the first days, but after the
peak it has the largest effect of the three. Once new infections dry up, how
quickly people recover decides how quickly the number infected falls. In a
model where recovered people return to the susceptible pool (SEIRS, the
dashed arrow in the first diagram), $\gamma$ would matter even more, because
faster recovery would refill the susceptible pool faster.

The next chart plots the three sensitivities against each other. They are
positively correlated: the parameters push the number infected in the same
direction at the same times. Early in the epidemic, $\delta$ and $\beta$ both
increase the spread; once it reaches capacity, both lose their effect
together.

<figure class="sm-diagram sm-chart">
<!-- covid:sensitivity-pairs -->
<svg viewBox="0 0 640 634" role="img" aria-label="The three sensitivity curves plotted against each other over the 63 days. All three move together: correlations 0.85 for beta and gamma, 0.98 for beta and delta, 0.759 for gamma and delta.">
<rect class="sm-d-panel" x="48" y="26" width="188" height="188"/>
<text class="sm-d-math" x="142" y="16" font-size="17" text-anchor="middle">β</text>
<path class="sm-d-series sm-d-c1" d="M48,127 L49.5,121.4 L51,115.7 L52.4,110.1 L53.9,104.5 L55.4,98.9 L56.9,93.4 L58.4,88.1 L59.8,82.9 L61.3,77.9 L62.8,73.2 L64.3,68.6 L65.8,64.4 L67.2,60.5 L68.7,56.8 L70.2,53.6 L71.7,50.6 L73.2,48.1 L74.6,45.9 L76.1,44.1 L77.6,42.7 L79.1,41.6 L80.6,41 L82,40.7 L83.5,40.7 L85,41.2 L86.5,42 L88,43 L89.4,44.5 L90.9,46.2 L92.4,48.1 L93.9,50.4 L95.4,52.8 L96.9,55.5 L98.3,58.3 L99.8,61.4 L101.3,64.5 L102.8,67.8 L104.3,71.2 L105.7,74.7 L107.2,78.3 L108.7,81.9 L110.2,85.5 L111.7,89.1 L113.1,92.8 L114.6,96.4 L116.1,100 L117.6,103.5 L119.1,106.9 L120.5,110.3 L122,113.6 L123.5,116.8 L125,119.9 L126.5,122.9 L127.9,125.8 L129.4,128.5 L130.9,131.1 L132.4,133.6 L133.9,136 L135.3,138.2 L136.8,140.2 L138.3,142.1 L139.8,143.9 L141.3,145.5 L142.7,146.9 L144.2,148.2 L145.7,149.4 L147.2,150.4 L148.7,151.3 L150.1,152.1 L151.6,152.7 L153.1,153.2 L154.6,153.5 L156.1,153.8 L157.5,153.9 L159,154 L160.5,153.9 L162,153.8 L163.5,153.6 L164.9,153.3 L166.4,152.9 L167.9,152.5 L169.4,152.1 L170.9,151.6 L172.3,151 L173.8,150.5 L175.3,149.9 L176.8,149.3 L178.3,148.7 L179.7,148.1 L181.2,147.5 L182.7,146.9 L184.2,146.3 L185.7,145.8 L187.1,145.2 L188.6,144.7 L190.1,144.2 L191.6,143.8 L193.1,143.3 L194.6,143 L196,142.7 L197.5,142.4 L199,142.2 L200.5,142.1 L202,142 L203.4,142 L204.9,142.1 L206.4,142.3 L207.9,142.6 L209.4,143 L210.8,143.5 L212.3,144.2 L213.8,144.9 L215.3,145.8 L216.8,146.8 L218.2,147.9 L219.7,149.2 L221.2,150.6 L222.7,152.1 L224.2,153.7 L225.6,155.5 L227.1,157.3 L228.6,159.3 L230.1,161.3 L231.6,163.4 L233,165.6 L234.5,167.8 L236,170.1"/>
<rect class="sm-d-panel" x="246" y="26" width="188" height="188"/>
<text class="sm-d-math" x="340" y="16" font-size="17" text-anchor="middle">γ</text>
<text class="sm-d-big" x="340" y="118" font-size="24" text-anchor="middle">0.85</text>
<text class="sm-d-label" x="340" y="140" font-size="11" text-anchor="middle">correlation</text>
<rect class="sm-d-panel" x="444" y="26" width="188" height="188"/>
<text class="sm-d-math" x="538" y="16" font-size="17" text-anchor="middle">δ</text>
<text class="sm-d-math" x="646" y="126" font-size="17" text-anchor="middle">β</text>
<text class="sm-d-big" x="538" y="118" font-size="24" text-anchor="middle">0.98</text>
<text class="sm-d-label" x="538" y="140" font-size="11" text-anchor="middle">correlation</text>
<rect class="sm-d-panel" x="48" y="224" width="188" height="188"/>
<path class="sm-d-speck" d="M173.5 231h0M177.1 234.6h0M184.5 237.8h0M193.6 241h0M203 244.3h0M211.8 247.4h0M219.4 250.3h0M225.2 252.9h0M228.5 255h0M229 256.5h0M226.4 257.4h0M220.8 257.7h0M212.8 257.4h0M203.1 256.9h0M192.7 256.2h0M182.2 255.6h0M172.2 255.3h0M162.9 255.3h0M154.6 255.7h0M147.1 256.6h0M140.5 257.8h0M134.7 259.3h0M129.6 261.2h0M125.1 263.4h0M121.1 265.8h0M117.5 268.4h0M114.3 271.3h0M111.3 274.3h0M108.7 277.4h0M106.2 280.7h0M103.9 284h0M101.8 287.5h0M99.8 291h0M97.9 294.6h0M96 298.2h0M94.3 301.9h0M92.6 305.6h0M91 309.3h0M89.4 313.1h0M87.8 316.8h0M86.3 320.6h0M84.7 324.4h0M83.3 328.2h0M81.8 332.1h0M80.3 335.9h0M78.9 339.7h0M77.4 343.5h0M76 347.4h0M74.6 351.2h0M73.2 355h0M71.7 358.9h0M70.3 362.7h0M68.9 366.6h0M67.5 370.4h0M66.1 374.3h0M64.7 378.1h0M63.3 382h0M61.9 385.8h0M60.5 389.7h0M59.1 393.5h0M57.7 397.3h0M56.4 401.2h0M55 405h0"/>
<text class="sm-d-label" x="42" y="400.8" font-size="11" text-anchor="end">−6</text>
<text class="sm-d-label" x="42" y="317.9" font-size="11" text-anchor="end">−3</text>
<text class="sm-d-label" x="42" y="235" font-size="11" text-anchor="end">0</text>
<rect class="sm-d-panel" x="246" y="224" width="188" height="188"/>
<path class="sm-d-series sm-d-c1" d="M246,378.9 L247.5,376.5 L249,374.2 L250.4,371.8 L251.9,369.4 L253.4,367 L254.9,364.7 L256.4,362.3 L257.8,360 L259.3,357.8 L260.8,355.7 L262.3,353.6 L263.8,351.5 L265.2,349.6 L266.7,347.8 L268.2,346.1 L269.7,344.4 L271.2,342.9 L272.6,341.5 L274.1,340.2 L275.6,339 L277.1,337.9 L278.6,336.9 L280,336 L281.5,335.1 L283,334.4 L284.5,333.7 L286,333.1 L287.4,332.6 L288.9,332.1 L290.4,331.7 L291.9,331.4 L293.4,331.1 L294.9,330.8 L296.3,330.5 L297.8,330.3 L299.3,330.2 L300.8,330 L302.3,329.9 L303.7,329.7 L305.2,329.6 L306.7,329.5 L308.2,329.5 L309.7,329.4 L311.1,329.3 L312.6,329.2 L314.1,329.1 L315.6,329.1 L317.1,329 L318.5,328.9 L320,328.8 L321.5,328.7 L323,328.6 L324.5,328.5 L325.9,328.4 L327.4,328.2 L328.9,328.1 L330.4,327.9 L331.9,327.7 L333.3,327.4 L334.8,327.2 L336.3,326.9 L337.8,326.6 L339.3,326.2 L340.7,325.7 L342.2,325.3 L343.7,324.7 L345.2,324.1 L346.7,323.4 L348.1,322.6 L349.6,321.6 L351.1,320.6 L352.6,319.5 L354.1,318.2 L355.5,316.8 L357,315.2 L358.5,313.4 L360,311.5 L361.5,309.4 L362.9,307.1 L364.4,304.6 L365.9,302 L367.4,299.1 L368.9,296.1 L370.3,292.9 L371.8,289.5 L373.3,286 L374.8,282.3 L376.3,278.6 L377.7,274.8 L379.2,271 L380.7,267.1 L382.2,263.4 L383.7,259.7 L385.1,256.2 L386.6,252.8 L388.1,249.8 L389.6,246.9 L391.1,244.5 L392.6,242.4 L394,240.7 L395.5,239.5 L397,238.8 L398.5,238.7 L400,239 L401.4,239.9 L402.9,241.4 L404.4,243.5 L405.9,246.1 L407.4,249.2 L408.8,252.8 L410.3,256.9 L411.8,261.5 L413.3,266.4 L414.8,271.7 L416.2,277.4 L417.7,283.2 L419.2,289.3 L420.7,295.6 L422.2,301.9 L423.6,308.3 L425.1,314.6 L426.6,321 L428.1,327.2 L429.6,333.3 L431,339.3 L432.5,345 L434,350.6"/>
<rect class="sm-d-panel" x="444" y="224" width="188" height="188"/>
<text class="sm-d-math" x="646" y="324" font-size="17" text-anchor="middle">γ</text>
<text class="sm-d-big" x="538" y="316" font-size="24" text-anchor="middle">0.759</text>
<text class="sm-d-label" x="538" y="338" font-size="11" text-anchor="middle">correlation</text>
<rect class="sm-d-panel" x="48" y="422" width="188" height="188"/>
<path class="sm-d-speck" d="M173.5 499.6h0M177.1 461.3h0M184.5 455.8h0M193.6 449.8h0M203 443.2h0M211.8 437.1h0M219.4 432.3h0M225.2 429.4h0M228.5 429h0M229 431.4h0M226.4 436.9h0M220.8 445.3h0M212.8 456h0M203.1 468.1h0M192.7 480.9h0M182.2 493.5h0M172.2 505.6h0M162.9 516.7h0M154.6 526.7h0M147.1 535.7h0M140.5 543.6h0M134.7 550.5h0M129.6 556.6h0M125.1 561.8h0M121.1 566.4h0M117.5 570.3h0M114.3 573.7h0M111.3 576.6h0M108.7 579.1h0M106.2 581.3h0M103.9 583.2h0M101.8 584.9h0M99.8 586.3h0M97.9 587.6h0M96 588.7h0M94.3 589.7h0M92.6 590.6h0M91 591.4h0M89.4 592.1h0M87.8 592.8h0M86.3 593.4h0M84.7 594h0M83.3 594.5h0M81.8 595.1h0M80.3 595.6h0M78.9 596h0M77.4 596.5h0M76 596.9h0M74.6 597.4h0M73.2 597.8h0M71.7 598.2h0M70.3 598.7h0M68.9 599.1h0M67.5 599.5h0M66.1 599.9h0M64.7 600.3h0M63.3 600.7h0M61.9 601.1h0M60.5 601.5h0M59.1 601.9h0M57.7 602.3h0M56.4 602.6h0M55 603h0"/>
<text class="sm-d-label" x="109.7" y="625" font-size="11" text-anchor="middle">−2</text>
<text class="sm-d-label" x="173.5" y="625" font-size="11" text-anchor="middle">0</text>
<text class="sm-d-label" x="42" y="564.1" font-size="11" text-anchor="end">−1</text>
<text class="sm-d-label" x="42" y="503.6" font-size="11" text-anchor="end">0</text>
<text class="sm-d-label" x="42" y="443.2" font-size="11" text-anchor="end">1</text>
<rect class="sm-d-panel" x="246" y="422" width="188" height="188"/>
<path class="sm-d-speck" d="M427 499.6h0M423.4 461.3h0M420.2 455.8h0M417 449.8h0M413.7 443.2h0M410.6 437.1h0M407.7 432.3h0M405.1 429.4h0M403 429h0M401.5 431.4h0M400.6 436.9h0M400.3 445.3h0M400.6 456h0M401.1 468.1h0M401.8 480.9h0M402.4 493.5h0M402.7 505.6h0M402.7 516.7h0M402.3 526.7h0M401.4 535.7h0M400.2 543.6h0M398.7 550.5h0M396.8 556.6h0M394.6 561.8h0M392.2 566.4h0M389.6 570.3h0M386.7 573.7h0M383.7 576.6h0M380.6 579.1h0M377.3 581.3h0M374 583.2h0M370.5 584.9h0M367 586.3h0M363.4 587.6h0M359.8 588.7h0M356.1 589.7h0M352.4 590.6h0M348.7 591.4h0M344.9 592.1h0M341.2 592.8h0M337.4 593.4h0M333.6 594h0M329.8 594.5h0M325.9 595.1h0M322.1 595.6h0M318.3 596h0M314.5 596.5h0M310.6 596.9h0M306.8 597.4h0M303 597.8h0M299.1 598.2h0M295.3 598.7h0M291.4 599.1h0M287.6 599.5h0M283.7 599.9h0M279.9 600.3h0M276 600.7h0M272.2 601.1h0M268.3 601.5h0M264.5 601.9h0M260.7 602.3h0M256.8 602.6h0M253 603h0"/>
<text class="sm-d-label" x="261.2" y="625" font-size="11" text-anchor="middle">−6</text>
<text class="sm-d-label" x="344.1" y="625" font-size="11" text-anchor="middle">−3</text>
<text class="sm-d-label" x="427" y="625" font-size="11" text-anchor="middle">0</text>
<rect class="sm-d-panel" x="444" y="422" width="188" height="188"/>
<text class="sm-d-math" x="646" y="522" font-size="17" text-anchor="middle">δ</text>
<path class="sm-d-series sm-d-c1" d="M444,473.8 L445.5,468.6 L447,463.6 L448.4,459 L449.9,454.7 L451.4,450.8 L452.9,447.3 L454.4,444.3 L455.8,441.8 L457.3,439.7 L458.8,438.2 L460.3,437.2 L461.8,436.7 L463.2,436.7 L464.7,437.2 L466.2,438.2 L467.7,439.7 L469.2,441.6 L470.6,444 L472.1,446.7 L473.6,449.9 L475.1,453.3 L476.6,457.1 L478,461.1 L479.5,465.4 L481,469.8 L482.5,474.4 L484,479.1 L485.4,483.9 L486.9,488.7 L488.4,493.5 L489.9,498.3 L491.4,503 L492.9,507.7 L494.3,512.2 L495.8,516.6 L497.3,520.9 L498.8,525.1 L500.3,529 L501.7,532.8 L503.2,536.4 L504.7,539.9 L506.2,543.1 L507.7,546.1 L509.1,549 L510.6,551.7 L512.1,554.2 L513.6,556.5 L515.1,558.6 L516.5,560.6 L518,562.4 L519.5,564.1 L521,565.6 L522.5,567 L523.9,568.3 L525.4,569.4 L526.9,570.4 L528.4,571.4 L529.9,572.2 L531.3,572.9 L532.8,573.6 L534.3,574.2 L535.8,574.7 L537.3,575.1 L538.7,575.5 L540.2,575.8 L541.7,576.1 L543.2,576.3 L544.7,576.5 L546.1,576.6 L547.6,576.7 L549.1,576.7 L550.6,576.7 L552.1,576.6 L553.5,576.5 L555,576.3 L556.5,576.1 L558,575.9 L559.5,575.6 L560.9,575.3 L562.4,574.9 L563.9,574.5 L565.4,574 L566.9,573.5 L568.3,572.9 L569.8,572.3 L571.3,571.6 L572.8,570.9 L574.3,570.2 L575.7,569.4 L577.2,568.6 L578.7,567.7 L580.2,566.8 L581.7,565.9 L583.1,565 L584.6,564 L586.1,563.1 L587.6,562.2 L589.1,561.2 L590.6,560.3 L592,559.5 L593.5,558.7 L595,557.9 L596.5,557.2 L598,556.5 L599.4,555.9 L600.9,555.4 L602.4,555 L603.9,554.7 L605.4,554.6 L606.8,554.5 L608.3,554.5 L609.8,554.7 L611.3,555 L612.8,555.4 L614.2,556 L615.7,556.6 L617.2,557.4 L618.7,558.3 L620.2,559.4 L621.6,560.5 L623.1,561.8 L624.6,563.1 L626.1,564.6 L627.6,566.1 L629,567.7 L630.5,569.3 L632,571"/>
<text class="sm-d-label" x="493.9" y="625" font-size="11" text-anchor="middle">−1</text>
<text class="sm-d-label" x="554.4" y="625" font-size="11" text-anchor="middle">0</text>
<text class="sm-d-label" x="614.8" y="625" font-size="11" text-anchor="middle">1</text>
</svg>
<figcaption>Each sensitivity against the others over the 63 days: each curve’s distribution on the diagonal, the pairs below, their correlations above.</figcaption>
</figure>

## Bayesian methods

With a single best set of parameters in hand, I explored the probability
distribution of the parameters given the data: the distribution of each
parameter on its own (the marginal distributions) and of pairs of parameters
together (the joint distributions).

### MCMC

`modMCMC` implements a Markov chain Monte Carlo (MCMC) method. It samples the
parameters by building a Markov chain whose distribution is the posterior
distribution of the parameters given the data. It starts from the fitted
parameters, and 1,394 of its 5,000 proposed steps were accepted.

```r
var0 <- Fit$var_ms_unweighted
cov0 <- summary(Fit)$cov.scaled * 2.4^2/5

MCMC <- modMCMC(f = SEIRcost2, p = Fit$par, niter = 5000, jump = cov0,
                var0 = var0, wvar0 = 0.1, updatecov = 50)
```

A pairs plot of the samples shows how the parameters relate to each other.

<figure class="sm-diagram sm-chart">
<!-- covid:mcmc -->
<svg viewBox="0 0 640 634" role="img" aria-label="The 5,000 MCMC samples of beta, gamma and delta: each parameter's distribution on the diagonal, pairs of parameters below, correlations above: 0.317 for beta and gamma, -0.962 for beta and delta, -0.33 for gamma and delta.">
<rect class="sm-d-panel" x="48" y="26" width="188" height="188"/>
<text class="sm-d-math" x="142" y="16" font-size="17" text-anchor="middle">β</text>
<path class="sm-d-series sm-d-c1" d="M48,213.9 L49.5,213.9 L51,213.7 L52.4,213.5 L53.9,213.1 L55.4,212.6 L56.9,212 L58.4,211.5 L59.8,211.1 L61.3,210.7 L62.8,210.1 L64.3,209.2 L65.8,207.8 L67.2,205.9 L68.7,203.5 L70.2,200.6 L71.7,197.5 L73.2,194.3 L74.6,191.4 L76.1,189 L77.6,187.4 L79.1,186.7 L80.6,186.8 L82,187.1 L83.5,187 L85,185.5 L86.5,182.2 L88,176.8 L89.4,169.7 L90.9,161.7 L92.4,153.7 L93.9,146.6 L95.4,140.6 L96.9,135.6 L98.3,131 L99.8,126 L101.3,120.6 L102.8,115 L104.3,109.4 L105.7,103.6 L107.2,97.2 L108.7,90 L110.2,82.2 L111.7,74.9 L113.1,68.8 L114.6,64.3 L116.1,61 L117.6,58.4 L119.1,56 L120.5,53.7 L122,51.2 L123.5,48.4 L125,45.2 L126.5,42.3 L127.9,40.7 L129.4,41.4 L130.9,45 L132.4,51.6 L133.9,60.4 L135.3,70.6 L136.8,81 L138.3,90.5 L139.8,98.1 L141.3,103.3 L142.7,106.4 L144.2,107.9 L145.7,108.8 L147.2,110.1 L148.7,112.6 L150.1,117.1 L151.6,123.8 L153.1,132.2 L154.6,141.6 L156.1,150.8 L157.5,158.8 L159,164.8 L160.5,168.8 L162,171.1 L163.5,172.4 L164.9,173.1 L166.4,173.6 L167.9,174 L169.4,174.5 L170.9,175.5 L172.3,177.4 L173.8,180.5 L175.3,184.7 L176.8,189.4 L178.3,194 L179.7,198 L181.2,200.9 L182.7,202.8 L184.2,203.7 L185.7,204.1 L187.1,204.2 L188.6,204.5 L190.1,205 L191.6,205.7 L193.1,206.6 L194.6,207.5 L196,208.2 L197.5,208.8 L199,209.4 L200.5,210 L202,210.6 L203.4,211.2 L204.9,211.7 L206.4,212 L207.9,212.3 L209.4,212.5 L210.8,212.7 L212.3,213 L213.8,213.3 L215.3,213.6 L216.8,213.7 L218.2,213.8 L219.7,213.9 L221.2,213.8 L222.7,213.7 L224.2,213.5 L225.6,213.3 L227.1,213.2 L228.6,213.2 L230.1,213.3 L231.6,213.5 L233,213.7 L234.5,213.8 L236,213.9"/>
<rect class="sm-d-panel" x="246" y="26" width="188" height="188"/>
<text class="sm-d-math" x="340" y="16" font-size="17" text-anchor="middle">γ</text>
<text class="sm-d-big" x="340" y="118" font-size="24" text-anchor="middle">0.317</text>
<text class="sm-d-label" x="340" y="140" font-size="11" text-anchor="middle">correlation</text>
<rect class="sm-d-panel" x="444" y="26" width="188" height="188"/>
<text class="sm-d-math" x="538" y="16" font-size="17" text-anchor="middle">δ</text>
<text class="sm-d-math" x="646" y="126" font-size="17" text-anchor="middle">β</text>
<text class="sm-d-big" x="538" y="118" font-size="24" text-anchor="middle">−0.962</text>
<text class="sm-d-label" x="538" y="140" font-size="11" text-anchor="middle">correlation</text>
<rect class="sm-d-panel" x="48" y="224" width="188" height="188"/>
<path class="sm-d-speck" d="M125.9 311.2h0M112 318.9h0M126.3 322.3h0M140.3 312.4h0M152 313.1h0M86 326.7h0M121.2 331.6h0M129.7 346.7h0M141.9 337.6h0M182.4 300.3h0M114.8 357.3h0M107.9 365.7h0M131.1 359.6h0M142.9 306.8h0M89.6 297.8h0M73.8 311.9h0M77.4 347h0M82.8 340.9h0M74.6 364.3h0M71.7 331.9h0M80.5 312.5h0M76.1 330.2h0M72.6 329.2h0M95.7 338.9h0M92 339.8h0M79.9 351.8h0M95.8 375.9h0M125.4 326.7h0M118.2 277.5h0M103.7 299.6h0M110.4 334.6h0M96.5 317.1h0M87.5 325.7h0M140.6 333.8h0M129.2 328.2h0M128.1 327h0M98 317.8h0M135.1 309.7h0M149.6 270.8h0M114.7 300h0M133.4 314.9h0M150.5 341.6h0M115.6 320.3h0M112.6 274.8h0M106.4 296.6h0M99.6 357h0M96.8 374.9h0M78.6 352.3h0M139.4 299.9h0M151.5 307h0M155.2 312.5h0M134.4 337h0M107.3 319.1h0M131.1 298.5h0M126.2 305.6h0M129.7 319.7h0M105.2 363.9h0M106.1 347.6h0M76.8 295h0M99.9 280.5h0M121.6 339.7h0M103.6 288.6h0M119.6 308.4h0M127.2 310.8h0M153.9 325.8h0M127.3 300.2h0M128.6 325.8h0M116.2 289.8h0M136.8 281.2h0M132 293.9h0M151.7 315.1h0M185.7 331.2h0M158.3 319.9h0M158.9 284.2h0M101.9 344.2h0M120.3 340.7h0M124.5 307.2h0M138.7 295h0M138.4 284.6h0M147 307.9h0M141.3 258.9h0M104.8 263.7h0M122.6 282h0M90.5 274.6h0M96.2 267.1h0M88.8 282.9h0M94 309.1h0M101.8 304.8h0M135.2 275.8h0M111.3 290.6h0M82.3 343.2h0M137.3 273.8h0M151.6 265.5h0M143.7 289.1h0M112.4 311.6h0M131.5 303.6h0M197.6 275h0M183.4 279.2h0M226.8 289.4h0M188.1 293.5h0M139.1 321.9h0M128.8 291.4h0M107.4 302.6h0M145 299.7h0M127.2 272.3h0M141.6 309h0M128.8 346.6h0M102.6 349.9h0M140.2 314.5h0M132.2 289h0M129.7 252h0M148.7 257.3h0M158.3 292.8h0M139.4 260.9h0M141.5 298.2h0M82.9 324.5h0M94.5 323.2h0M95 354h0M139.4 322.8h0M159.9 361.5h0M164.9 337.6h0M146.3 339.1h0M127.3 326.4h0M139.6 302.3h0M171.1 270h0M132.5 263.7h0M143.7 290.6h0M96.7 295.2h0M80.4 333.1h0M117.6 311.8h0M99 329h0M134.9 325.1h0M129.1 329.4h0M102.1 337.8h0M106.1 303.8h0M97.2 332.8h0M83.9 361.9h0M72.7 373.6h0M99.9 297h0M101.4 341.3h0M96.1 283.6h0M114.3 287.9h0M91.8 327.7h0M124.1 326h0M154.8 292.8h0M148 262.1h0M131.9 323.7h0M173.1 309h0M166.9 302.3h0M140.7 340h0M160.8 366.7h0M148.6 323.4h0M128.4 332.8h0M110.3 329.5h0M107.2 320.6h0M164 309.7h0M102.9 341.6h0M119.2 291.4h0M103.5 313.5h0M118.2 351h0M90.5 325.6h0M146 246.9h0M108.5 324h0M133.2 281.4h0M128.5 298.6h0M154.3 326.6h0M92.1 352.2h0M151.1 321h0M133.3 301.4h0M122.8 285.2h0M86.9 300.9h0M113.4 274.6h0M102.5 272.6h0M113.3 276.4h0M79.9 315.1h0M95.2 283.1h0M110.2 271.1h0M175.6 238.1h0M184.2 258.6h0M143.4 301.5h0M120.8 343.7h0M142.4 326.4h0M114.3 360.6h0M110.8 346h0M112.9 343.5h0M158.1 315.1h0M152.7 317.3h0M169.4 316.4h0M179.8 289.2h0M133.5 275.2h0M150.1 270.1h0M183.5 273h0M143.5 290.3h0M152 321.7h0M170 327.1h0M152.2 297.8h0M118.1 328.1h0M105.6 315.4h0M98 337.7h0M97.3 320.6h0M119.1 319.2h0M95.5 314.9h0M94.4 311.9h0M103.2 314h0M81.6 362.8h0M91.2 332.8h0M126.6 320.6h0M116.4 306.2h0M126.8 301.8h0M138.8 310.7h0M110.7 298.6h0M115.1 331.3h0M163.1 319.1h0M112.7 293.6h0M115.1 300.6h0M85.6 313.9h0M85.7 311.6h0M100.2 302.1h0M145 323.6h0M160 338.1h0M104.6 334.3h0M121.7 319.8h0M143.6 323.1h0M120.9 342.8h0M98.7 343.8h0M107.9 332.2h0M148.1 325h0M122.9 319.5h0M117.5 321.6h0M120.2 322.9h0M113.4 320.9h0M128.9 324.2h0M128.5 331.7h0M128.5 314.7h0M116.2 357.2h0M119 355.7h0M119.9 295.4h0M134.2 298h0M154.5 263h0M147.4 307.3h0M121.6 289.2h0M142.5 293.3h0M109.2 286.7h0M110.1 278.6h0M93.5 286.7h0M178.8 296.4h0M135.1 356h0M129.4 359.6h0M80.5 335.2h0M90.9 304.1h0M115.4 310.7h0M55 361.6h0M78.8 311.3h0M103.8 280.7h0M131 277h0M186.9 325h0M229 260.9h0M206.9 282.3h0M128 323.6h0M117.7 323.9h0M160.3 283.8h0M199.1 297.2h0M174 301.2h0M120.3 336.5h0M148.6 331.4h0M128.1 324.8h0M128 308.7h0M122.7 299.9h0M149.8 277.7h0M131.1 296.4h0M148 286.2h0M129.6 271.8h0M95.2 297.7h0M87.6 291.2h0M87.2 293.6h0M130.3 279.9h0M158.4 293.6h0M120.9 279.4h0M81.9 356h0M155.9 354h0M146.9 320.1h0M86.8 342.4h0M96.6 326.1h0M150 280h0M131.1 275.9h0M99.9 295.1h0M134.6 312.3h0M88.1 315.7h0M147.1 261.9h0M91.3 323.4h0M139.6 270.7h0M133.3 283.7h0M108.5 289h0M117.4 285.9h0M167.4 292h0M157.8 301h0M154.8 270.3h0M170 265.6h0M179.2 231h0M149.2 246.3h0M117.5 286.2h0M110.8 302.8h0M75 320.1h0M93.9 324.7h0M149.4 318.3h0M144.1 299h0M113.5 291.8h0M143.7 268.2h0M90.8 307.8h0M98.1 289.8h0M91.8 316.6h0M131.5 337.8h0M120.7 297.4h0M138.7 315.1h0M131.6 284.1h0M107.9 280.6h0M121.6 250.6h0M78.4 285.1h0M77.4 322.6h0M94.1 328.3h0M156.3 281.4h0M133.4 294.8h0M117.6 319.5h0M136.7 299.1h0M140.4 296.7h0M112.4 321.9h0M114.1 303.7h0M123 325.5h0M141.2 308.5h0M141.2 304.9h0M111.4 322.8h0M151.1 282.4h0M100.6 326.7h0M75.1 316.4h0M93.7 284h0M122.4 281.9h0M132.5 270.7h0M143 276.9h0M152.1 310.1h0M132.3 331.9h0M157.1 295.2h0M121 277.4h0M132.8 286.5h0M150 276.7h0M119.3 310.7h0M140 332.5h0M127.9 338.9h0M149.8 349.6h0M124 291.3h0M120.9 292.9h0M120.6 336.3h0M171.8 287.3h0M128 275.7h0M148.9 290.6h0M131.4 307.7h0M153.4 319.6h0M143.7 334h0M114.5 344.5h0M127.7 306.4h0M126.5 313.5h0M164.3 294.5h0M162.6 363h0M169.2 378.1h0M125.4 334.2h0M78.8 338.9h0M144.2 264.8h0M121.8 330.9h0M125.7 305.8h0M155.1 305.6h0M137.5 298.9h0M114.1 287.6h0M123.3 328.4h0M85 311.9h0M81.8 339.3h0M94.1 355.8h0M105.4 367.3h0M147.7 352.4h0M144.6 299.8h0M139.5 295.2h0M170.5 303.5h0M129.2 308.1h0M129.1 323.3h0M131.6 335.3h0M128.4 340.8h0M116.7 327.6h0M112.7 346.4h0M97.9 360.7h0M87.7 341.8h0M98.1 330.6h0M164.9 311.5h0M132.2 309.1h0M147.2 305.2h0M147.3 277.9h0M129.5 300h0M124.9 340.3h0M112.3 327.9h0M77.7 333.1h0M110.1 289.5h0M146.8 291.4h0M141 266.7h0M101.3 276.2h0M148.4 316.3h0M126.6 318.6h0M132.2 317.6h0M131.7 311.5h0M127.6 301h0M127.7 295.8h0M111.9 308.4h0M109.2 294.8h0M124.8 304.1h0M129.3 282.5h0M142.4 291.8h0M144.8 322.3h0M136 335.6h0M160.9 328.3h0M107.3 327h0M151.7 329.6h0M139.8 306.1h0M136.1 340.5h0M117.3 363.5h0M111 345.2h0M103.8 335.3h0M103.5 314.4h0M111.9 352.4h0M112.9 318.3h0M150 306.3h0M130.6 316.3h0M104.7 293.2h0M124.9 289.2h0M115.5 322h0M112.8 311h0M95.7 345.2h0M93.6 326.4h0M107.9 274.6h0M146.6 284.9h0M165.4 291.4h0M152.4 303.2h0M157.3 286.4h0M128.7 293.4h0M111.2 327h0M129.4 330.1h0M117.1 303.6h0M127.2 289.7h0M169 312h0M138.9 319.1h0M111.6 308h0M115.8 331.8h0M131.4 298.3h0M125.4 290.8h0M136.3 309.9h0M139.5 295.9h0M116.1 286.8h0M147 292.8h0M120 296.3h0M128.5 290.4h0M100.4 328.9h0M128 302.8h0M113.3 304.4h0M116.3 294.6h0M96.6 297.7h0M153 329.2h0M147.2 284h0M127.6 348.7h0M112.1 310.7h0M92.3 342.5h0M87.3 320.3h0M94.6 372.1h0M74.5 343h0M73.6 327.7h0M73.7 335.9h0M85.3 318.4h0M95.4 311.9h0M124.4 333.4h0M137.5 307.3h0M128 356.8h0M174.6 327h0M134 308.3h0M174.2 285.2h0M171.6 288.6h0M163.6 315.8h0M97.1 314.7h0M162 301h0M120.7 317.7h0M105.6 331.1h0M112 340.7h0M109.8 318.7h0M78 338.3h0M89.9 350.3h0M76.5 354.8h0M59.5 352.1h0M62 367.5h0M82.7 366.7h0M77.6 361.6h0M104.1 357.2h0M152 335.2h0M116.6 339.6h0M132.2 344.9h0M140 327.8h0M111.7 305.2h0M118 311.5h0M143.3 296.8h0M174.6 285h0M170.9 294.1h0M105.1 316h0M117.7 311.8h0M94.1 312.4h0M83.7 297.8h0M138.3 284.6h0M104.9 280.2h0M116.1 265.4h0M124.4 290.8h0M112 303.6h0M155.4 273.2h0M172.5 320.8h0M169.1 341.1h0M120.3 357.4h0M164.7 326.7h0M125.9 339.6h0M146.7 299.3h0M113.2 319.7h0M122.2 320.8h0M135.8 274.3h0M135.1 317.7h0M130.6 318.5h0M118 327.8h0M144.8 307.3h0M156.7 327.8h0M125.2 343.3h0M116 272.3h0M140.8 301.8h0M151.7 304.2h0M138.3 339.4h0M189.3 353.1h0M191.8 280.7h0M176.1 282.1h0M158.7 256.9h0M208.3 262.6h0M197.9 284.1h0M177.9 271.4h0M119.1 274.3h0M139.9 296.6h0M123.2 296.5h0M121.3 309.5h0M118.6 300.5h0M142.6 290.4h0M122.9 296.7h0M159.6 287.2h0M136.8 296.7h0M96.8 294.5h0M101.4 288.8h0M96.8 275.4h0M113.3 283.1h0M142 281.5h0M160.7 272.8h0M152.3 336.3h0M125.8 310.8h0M155.8 331.1h0M163.1 349.4h0M173.8 358.3h0M194.8 320h0M184.8 311.7h0M103.4 300.8h0M112.6 338.6h0M90.7 313.4h0M109.9 315.1h0M117.5 281.8h0M136.5 262.9h0M109.4 277.1h0M104.5 251.5h0M126 263.8h0M138.5 304.1h0M102.8 317.8h0M119.3 271.6h0M116 280.2h0M103.9 308.3h0M118.5 338.5h0M112.8 318h0M113.2 305.9h0M117.5 330.9h0M102.3 275.5h0M123.7 303.2h0M120.7 289.4h0M114.9 254.4h0M131.2 243.9h0M96.1 265.3h0M119.8 280.9h0M137.8 304.8h0M92 297.1h0M92.2 293.3h0M94.6 307.2h0M148.2 291h0M124.2 269.7h0M133.7 280.4h0M143.1 305.2h0M121 323.5h0M114.3 320.4h0M136 336h0M143.1 295.5h0M117.7 337.9h0M106.3 312.6h0M117.4 295.7h0M104.3 294.1h0M113.2 283.4h0M109.8 286.1h0M135.1 306.7h0M150 292.8h0M147.8 296.6h0M136.9 273.7h0M124.7 284h0M109 307.3h0M105.3 304.3h0M96.8 298.6h0M102.9 294.9h0M170 297.9h0M162.2 313.8h0M114.8 360.9h0M142 352.4h0M163.9 321.7h0M149.3 266.8h0M109.2 304h0M91.1 353.1h0M100.2 319.3h0M67.7 334.5h0M107.5 281.6h0M148.5 273.7h0M125.2 293.8h0M158.2 248.1h0M129.9 281.3h0M104.9 325.9h0M100.2 334.8h0M122 359.4h0M157.1 322.8h0M119.5 323.9h0M166.2 288.4h0M115.9 309.2h0M104.2 284.1h0M125 322.5h0M147.4 315.8h0M192.1 291.7h0M167.6 316.6h0M102.6 324.7h0M115.2 308.6h0M126.7 311.5h0M104.8 330.8h0M121 346.3h0M100.5 369.2h0M125 346.2h0M119 345.3h0M121.5 343h0M129.4 286.9h0M122.2 282.4h0M145.5 311.1h0M135.2 337.3h0M106.1 291.6h0M135.7 305.3h0M162.3 288.4h0M147.3 326h0M176.4 281.3h0M171.9 280.3h0M124.3 268.2h0M118.7 261.8h0M115.5 269.5h0M131.2 284.4h0M146.6 297.1h0M161.8 312.8h0M156.7 302.9h0M119.4 336.7h0M108.4 338.9h0M93.2 361.8h0M84.5 362.8h0M101.2 287.1h0M106.8 323.6h0M106.4 309.4h0M125 376h0M107.4 355h0M105.2 352.6h0M102.6 327h0M127.5 296.5h0M121.2 308.9h0M103.1 313.5h0M113.3 315.9h0M152.7 289.6h0M166.3 308.1h0M126.7 333.9h0M107.8 310.1h0M117.8 322.8h0M141.7 312.4h0M198.9 291.9h0M210.4 276.3h0M156.5 272.3h0M112.1 310.1h0M143.9 306.5h0M177 321.9h0M141.1 318.5h0M126.1 261h0M104.6 321.3h0M141.1 318.1h0M100.7 338.6h0M113.2 282.4h0M106.1 285.7h0M156.7 272.4h0M149.9 282.3h0M168.2 301.1h0M115.7 253.5h0M102.6 272h0M136.5 249.3h0M151.7 284.4h0M151 310.2h0M128.4 279.1h0M136.4 293.8h0M88.7 319.2h0M120.7 344.8h0M133.1 344.9h0M106.6 367.4h0M98.3 346.7h0M129.3 311.6h0M130.2 322.7h0M117.5 291.6h0M173.5 304.2h0M136 334.6h0M148.1 335h0M143.9 316.3h0M79.5 321.7h0M116.6 322.6h0M98 308.3h0M110.3 319.3h0M114 317.1h0M102.2 321.9h0M111.8 299.1h0M155.8 296.4h0M171.9 299.1h0M167.7 272.6h0M138.2 258.9h0M124.5 247.6h0M95 277.7h0M87.4 341h0M152.5 292h0M163.7 316h0M199.9 305.6h0M186.8 283.8h0M211.2 301h0M174.3 345.8h0M124.6 268.9h0M129.6 273.5h0M125.7 340.8h0M131 324.7h0M128.3 323.9h0M165.5 295h0M195.6 287.3h0M190.4 275.8h0M173.5 276.2h0M189.8 236.2h0M163.1 284.8h0M155.7 288.1h0M131.1 333h0M168.3 335.2h0M141.7 308.3h0M147.6 301.9h0M144 281.4h0M143.9 301.6h0M155.9 307.3h0M135.1 323.6h0M127.7 323.1h0M101.1 337.2h0M113.9 314.4h0M140.2 346.9h0M129.2 327h0M135.8 326.1h0M108 327.9h0M150.2 336.5h0M168.9 324.4h0M154 331.5h0M148.1 330.4h0M119 338h0M127 330.5h0M112.5 331.8h0M123.8 374.5h0M129.1 361h0M110.3 355.9h0M102.2 300.5h0M140.1 308.4h0M129.9 314h0M136.2 329.2h0M125.3 325h0M125.1 321.2h0M106.2 338.3h0M104.8 330h0M151.7 325.9h0M153 324.5h0M90.5 348.1h0M101.4 346.5h0M89.5 360.8h0M79.5 380.5h0M104.3 306h0M118.3 301.3h0M178.5 297.4h0M172.3 292.7h0M123.3 344.8h0M149.4 328.8h0M169.3 312.2h0M171.2 303.7h0M160.7 276.8h0M170.1 298.8h0M124.6 326.7h0M136.8 293.2h0M140.7 295.9h0M152.8 336.9h0M123.9 331.7h0M106.2 324.1h0M137.4 274.2h0M115.9 330.2h0M147.3 303.7h0M199.1 321.6h0M144.8 320.3h0M107.6 316.8h0M109.2 290.4h0M123.6 295.3h0M160.1 286.5h0M123.9 328.2h0M126.5 303.5h0M129.4 302.3h0M153.5 291.7h0M174 321.5h0M186.9 315.4h0M152.7 333h0M150.8 311.5h0M151.3 318.1h0M125.4 340.8h0M155 331.1h0M139.9 304.2h0M184.7 298.4h0M174.1 288h0M149.6 309.1h0M144.9 300.4h0M146.6 307.4h0M150.5 314h0M186.2 329.8h0M145.9 327.3h0M152 361.6h0M127.6 333.3h0M108.8 331.9h0M130.9 331.9h0M112.1 274.7h0M100.2 285.2h0M122.4 281.2h0M149.9 305.6h0M138.3 337h0M133 333.7h0M114.4 351.8h0M94 351.2h0M101.3 353.3h0M95.4 362h0M137.9 339.4h0M106 371.1h0M134 372.3h0M164.7 344.3h0M136.6 357.9h0M168.2 335.5h0M116.2 315.3h0M121.6 342.3h0M131.3 325.4h0M103.3 300.2h0M104.9 341.4h0M117.4 320.8h0M116 288.8h0M146 277h0M133.7 298.6h0M131.4 303.8h0M154.8 317h0M184.3 294.1h0M155.7 308.3h0M150 285.4h0M167.1 301.3h0M194 278.4h0M170.4 294.8h0M157 316h0M184.3 300h0M174.8 298.3h0M154.1 296.2h0M131.3 313.3h0M131.3 298.3h0M128 327.3h0M127 299.3h0M124.6 324.2h0M124.2 333.3h0M128.7 325.7h0M130.3 335.7h0M108.7 305.1h0M126.1 295.5h0M126 323.8h0M98.1 355.8h0M112.9 301.8h0M137 286.8h0M104.7 310.5h0M145.5 294.9h0M120.5 307.6h0M105.4 339.8h0M128.5 357.1h0M93.1 332.2h0M93.9 316.8h0M126.1 337.5h0M103.4 353.1h0M118.1 309.8h0M135.1 293.3h0M135.9 316.2h0M140.7 325h0M160.6 273.2h0M145.1 321.8h0M166.6 301.6h0M138.3 313.5h0M148.3 310.7h0M159.8 279.2h0M110.1 333.2h0M131.9 343.9h0M149.7 344.7h0M149.8 311.7h0M96.3 348.8h0M136.4 339.3h0M102.7 315.6h0M129.1 345.1h0M119.4 333.3h0M138.3 335.1h0M96 323.3h0M106.4 323.8h0M108.4 372h0M122.2 355.7h0M130.5 312.8h0M93.2 339.5h0M85 343h0M97.5 355.7h0M111.1 359.2h0M125.2 315.7h0M137 292.8h0M138.8 289.2h0M125.8 345.5h0M141.3 331.1h0M145.6 311.7h0M136.5 312.2h0M94.4 330.2h0M132.1 339.1h0M89.9 315.7h0M80.7 332.1h0M127.7 322.3h0M135.9 336.7h0M172.2 293h0M128.6 323.6h0M116.5 343.4h0M154 311.2h0M134 329.5h0M91.9 316.8h0M110.9 340.3h0M135 334.6h0M113.9 304.3h0M103.6 303.7h0M113.1 340.1h0M141 320.6h0M154.1 304.6h0M135.2 322.7h0M126.5 321.9h0M145.8 289.1h0M143.7 286h0M127.5 314.4h0M105.9 308.3h0M102.1 348.1h0M108.1 322.3h0M137.7 295.2h0M176.5 288.2h0M168.8 296.3h0M156.6 281.7h0M118.1 326.1h0M93.4 305.2h0M100.7 314.9h0M112.6 280.7h0M118.2 297.7h0M185.8 262.3h0M168.5 281.8h0M198.4 287.8h0M178.4 307.8h0M156.9 326.1h0M144.9 314.8h0M123.3 303.7h0M133.5 316.7h0M136.5 343.7h0M143.8 296.5h0M156.7 278.3h0M108.8 309.6h0M152.1 313h0M127.5 307.8h0M117.5 339.9h0M107.3 310.5h0M137.1 317.4h0M134.7 337.6h0M124.7 333h0M122 336.8h0M117.1 337.6h0M116.6 344.1h0M145.9 328.8h0M129.4 326h0M139.5 287.5h0M121.6 305.8h0M106.5 306.9h0M124.5 321.4h0M133.5 323.5h0M156.5 328.3h0M143.7 270.9h0M143.6 271h0M92.9 316.7h0M128.9 319.4h0M100.7 335.5h0M110.8 244.6h0M138.1 236.2h0M122.8 248.9h0M136 277.9h0M174.3 271.4h0M139.1 319.5h0M153 273.8h0M117.1 272.7h0M156.5 253.6h0M110.6 327.1h0M106.7 340.3h0M118.3 301.2h0M140.4 284.4h0M133.8 277.1h0M102 329h0M121.9 282.8h0M126.4 297.2h0M134.5 312.5h0M134.9 317.3h0M110.1 298.8h0M117 294.3h0M106.4 329.3h0M131.2 319h0M108.8 339h0M121.3 313.5h0M138.2 318.8h0M134.7 306.8h0M153.3 314.5h0M144.1 276h0M141.2 314.3h0M143.7 343.7h0M148.3 320.6h0M116.8 304.7h0M107.9 348.6h0M108 348.4h0M120.1 361.3h0M106.1 376.9h0M154.6 314.8h0M166.6 348.2h0M109.5 373.2h0M81.9 350.8h0M95.5 324.8h0M111.1 340.3h0M106.4 292.3h0M140.1 318.9h0M121.3 325.2h0M132.9 320.5h0M111.6 286.3h0M121 309.6h0M109.3 361.4h0M78.2 366.9h0M76.5 352.9h0M80.1 366.2h0M96.5 405h0M121.2 362.2h0M72.6 369.7h0M71 382.4h0M67.9 317.4h0M65.8 335.8h0M83.2 329.4h0M95 312.4h0M107.2 294h0M99.5 340.1h0M97.8 349.8h0M131.3 327.8h0M130.7 342.7h0M110.4 342.3h0M118.8 311h0M114.9 323.9h0M132.5 282.2h0M133.2 263.4h0M176.6 281.6h0M158 274h0M169.6 279.3h0M153.3 281.3h0M118.1 299.2h0M111.4 302.9h0M147.2 273.4h0M128.6 278.5h0M123.5 275.3h0M134.8 292.3h0M104.8 351.9h0M140.3 268.3h0M133.4 338h0M138.4 305.9h0M143 277.7h0M130.4 290.6h0M118.1 312.7h0M146.2 336.3h0M142.1 350.6h0M106.4 353.3h0M92.7 313.9h0M103 325h0M97.3 326.6h0M130.1 330.7h0M161.1 303.3h0M98 333.2h0M134.4 330.8h0M135.9 290.7h0M126.4 311.8h0M148.8 284.4h0M127 284.7h0M135.9 290.1h0M104 319.3h0M143.5 322.1h0M134.7 341.8h0M140.2 340.3h0M119 354.2h0M94.9 310.9h0M144.5 261.7h0M88.1 278.9h0M71.9 329.3h0M74.7 369.5h0M106.4 363.8h0M178.1 326.2h0M156.3 290.5h0M118.1 297.3h0M97.9 340.4h0M121.7 344.7h0M105.4 369.1h0M115.1 334.8h0M117.6 331.5h0M136 313.2h0M130 315.9h0M99.5 328.9h0M143.1 291.7h0M153.5 278.4h0M155.5 324.8h0M136.7 307h0M138.8 319.9h0M112.6 344.2h0M138.5 321.3h0M150.8 285.9h0M130.7 288h0M114.2 319.2h0M137.3 342h0M123.4 311.9h0M112.2 335.8h0M96.7 321.6h0M131.7 284.3h0M117.9 289.1h0M111.7 277.9h0M101.4 290.5h0M126.9 320.3h0M125.4 325.3h0M124 265.3h0M136.6 293h0M109 310.4h0M91.9 268h0M93.2 287.8h0M134.4 278.3h0M118 284.7h0M90.5 311.6h0M75.5 337.2h0M65.8 318.4h0M68 345.7h0M91.2 310.7h0M99.6 290.3h0M92.9 356.2h0M107.8 356h0M93.2 347.5h0M137.3 341.2h0M112.6 364.4h0M135 351.2h0M149.3 321.1h0M160.1 316.3h0M160.8 312h0M177.5 290.3h0M135.2 329.6h0M115.9 316.8h0M123.9 307.1h0M133 324.2h0M127.8 335.8h0M204.4 305.1h0M165.1 292.2h0M114.6 333.1h0M132.8 292.2h0M147 312.6h0M112.8 345.7h0M110.5 336.1h0M128.4 308.6h0M119.8 319.1h0M133.8 257.3h0M163.5 252h0M150.2 290.6h0M129.2 283.9h0M138.1 276.3h0M128.6 265.5h0M120.2 279h0M127.6 266.5h0M118.9 287.1h0M129.7 283.2h0M142.4 272.5h0M128.2 336h0M123.5 282.6h0M162.3 288h0M149.1 318.9h0M167.8 346h0M159.2 342.7h0M134.6 376h0M123.8 347.7h0M167.5 324.1h0M178.9 317.8h0M137.8 343.8h0M177.3 315h0M136.9 295.2h0M153.8 290.9h0M143.2 301.2h0M115.6 280h0M95 286.3h0M101.7 276.6h0M131.5 297.8h0M183.4 281.7h0M104.4 350.5h0M88.6 347.9h0M119.3 356.9h0M147 338.7h0M148.7 325.8h0M113.7 315.7h0M115.8 287.6h0M110.8 326.1h0M114.4 319.6h0M105.7 298.7h0M124 295.4h0M98.3 314.7h0M122.8 289.8h0M98.2 302.4h0M107.3 241.8h0M74.1 278.5h0M71.1 311.6h0M75.8 325.1h0M80 305.6h0M142.8 300.2h0M121.2 285.8h0M131.8 284.4h0M147.5 276.8h0M104.1 305.2h0M113 314.6h0M122.1 288.7h0M97.8 299.8h0M84.1 313.9h0M110.2 254h0M130.1 239.6h0M176.7 240.3h0M181.7 244.3h0M132.4 238.8h0M130 283.4h0M110.1 283.5h0M90.6 342.9h0M100.7 335.6h0M105.6 330.7h0M99 331.3h0M121.2 333.5h0M127.6 278.1h0M122.8 296.4h0M103.1 313.5h0M154.1 289.7h0M113.4 289.5h0M118.2 272.5h0M129.4 281.6h0M123.1 281h0M107.1 308.4h0M132.6 298.8h0M102.7 325h0M112.7 261.7h0M118.4 283.8h0M135.6 259.9h0M126.5 290.8h0M117.2 284.6h0M93.9 313.7h0M101.9 312h0M121.7 271.8h0M140.5 310.6h0M123.9 331.1h0M105.3 350.6h0M76.9 348.7h0M79.4 371.2h0M101.7 376.7h0M91.5 391.5h0M97 378.4h0M72 353.3h0M110.1 328.6h0M117.7 353.3h0M147.2 335h0M123.3 304.5h0M128.9 289.6h0M69.5 332.7h0M103.4 343h0M88.4 348.5h0M93.1 328.8h0M128.3 309.2h0M143.9 268.8h0M107.1 279.7h0M95.9 302.2h0M97.2 331.3h0M121.2 338h0M94.8 347.2h0M179.2 301.9h0M121.2 326h0M140.8 340.1h0M92.1 324.5h0M129.9 295.6h0M127.6 298.9h0M132.7 316.7h0M147.2 293h0M133.7 336.5h0M115.7 364.6h0M88.1 326.9h0M160.3 307h0M162.6 291.9h0M128 319h0M102.9 360.6h0M154.8 326.8h0M110.2 342.8h0M93.1 346.7h0M141.1 328.4h0M129.5 300.2h0M122.3 298.7h0M133.1 310.3h0M131.9 314h0M157.3 306.9h0M136 271.4h0M97.8 318.9h0M102.2 322.6h0M117 314.9h0M93.9 323h0M110.1 371.8h0M108.8 344h0M97.6 332.2h0M143.4 325.5h0M128.7 338.3h0M153.2 290.6h0M145.8 297.1h0M122.7 346.4h0M153.6 341.8h0M159.7 323.2h0M203.6 296.2h0M190.9 274.6h0M188.9 244.5h0M165.5 241h0M209.5 247.1h0M172.7 259.6h0M173.9 244.5h0M144.4 243.7h0M146.7 310.8h0M163.7 264.4h0M99.8 282.7h0M114 294.8h0M133.5 280.9h0M135.7 296.4h0M139.6 277h0M143.5 302.4h0M117.6 292.7h0M138.6 285.3h0M150.2 305.7h0M132.8 275.1h0M154.9 288.4h0M95.4 297h0M99.5 322.4h0M69.2 327.9h0M91.1 283h0M93.2 322.6h0M81.8 340.4h0M133.6 280.5h0M132 262.9h0M169.3 286.6h0M138.5 302.8h0M141.7 278.2h0M92.5 288.6h0M143 272h0M96.5 322.9h0M119.9 290.9h0M110.5 309.5h0M82.3 324.6h0M117 286.2h0M114 288h0M128 320.5h0M111.2 338.8h0M127.8 322.2h0M110.5 315.2h0M127.1 323.6h0M128.3 343.2h0M117.8 320.8h0M129.3 310h0M137.2 300.6h0M102.5 325h0"/>
<text class="sm-d-label" x="42" y="370.2" font-size="11" text-anchor="end">0.069</text>
<text class="sm-d-label" x="42" y="314.5" font-size="11" text-anchor="end">0.071</text>
<text class="sm-d-label" x="42" y="258.9" font-size="11" text-anchor="end">0.073</text>
<rect class="sm-d-panel" x="246" y="224" width="188" height="188"/>
<path class="sm-d-series sm-d-c1" d="M246,411.9 L247.5,411.9 L249,411.9 L250.4,411.8 L251.9,411.8 L253.4,411.8 L254.9,411.8 L256.4,411.8 L257.8,411.9 L259.3,411.9 L260.8,411.9 L262.3,411.9 L263.8,411.8 L265.2,411.8 L266.7,411.7 L268.2,411.6 L269.7,411.4 L271.2,411.1 L272.6,410.6 L274.1,410.1 L275.6,409.4 L277.1,408.6 L278.6,407.7 L280,406.7 L281.5,405.5 L283,404.2 L284.5,402.9 L286,401.6 L287.4,400.3 L288.9,399 L290.4,397.3 L291.9,395.3 L293.4,392.8 L294.9,389.9 L296.3,387 L297.8,384.1 L299.3,381.4 L300.8,379.1 L302.3,377 L303.7,374.9 L305.2,372.3 L306.7,368.5 L308.2,363.3 L309.7,356.5 L311.1,348.7 L312.6,340.7 L314.1,333.1 L315.6,326.4 L317.1,320.6 L318.5,315.4 L320,310.6 L321.5,305.9 L323,300.8 L324.5,294.7 L325.9,287.2 L327.4,278.1 L328.9,267.8 L330.4,257.3 L331.9,248.1 L333.3,241.5 L334.8,238.7 L336.3,239.6 L337.8,243.5 L339.3,249.2 L340.7,255 L342.2,259.7 L343.7,262.4 L345.2,263.4 L346.7,263.6 L348.1,263.8 L349.6,264.6 L351.1,266 L352.6,267.3 L354.1,268 L355.5,268.2 L357,267.9 L358.5,267.5 L360,267.5 L361.5,268 L362.9,269.2 L364.4,271.4 L365.9,274.7 L367.4,279.2 L368.9,284.7 L370.3,290.8 L371.8,297.1 L373.3,303.2 L374.8,309 L376.3,314.6 L377.7,320.1 L379.2,325.7 L380.7,331.4 L382.2,337.5 L383.7,344.3 L385.1,351.6 L386.6,359.3 L388.1,366.9 L389.6,373.8 L391.1,379.5 L392.6,384.1 L394,387.7 L395.5,390.6 L397,393.2 L398.5,395.5 L400,397.6 L401.4,399.2 L402.9,400.4 L404.4,401.2 L405.9,401.6 L407.4,401.8 L408.8,402.1 L410.3,402.4 L411.8,402.8 L413.3,403.3 L414.8,404 L416.2,404.7 L417.7,405.6 L419.2,406.6 L420.7,407.6 L422.2,408.5 L423.6,409.4 L425.1,410.1 L426.6,410.7 L428.1,411.1 L429.6,411.4 L431,411.6 L432.5,411.8 L434,411.9"/>
<rect class="sm-d-panel" x="444" y="224" width="188" height="188"/>
<text class="sm-d-math" x="646" y="324" font-size="17" text-anchor="middle">γ</text>
<text class="sm-d-big" x="538" y="316" font-size="24" text-anchor="middle">−0.33</text>
<text class="sm-d-label" x="538" y="338" font-size="11" text-anchor="middle">correlation</text>
<rect class="sm-d-panel" x="48" y="422" width="188" height="188"/>
<path class="sm-d-speck" d="M125.9 542.3h0M112 530.6h0M126.3 546h0M140.3 557.1h0M152 565.8h0M86 496.5h0M121.2 539.3h0M129.7 552.2h0M141.9 558.8h0M182.4 581.7h0M114.8 528h0M107.9 523.6h0M131.1 550.9h0M142.9 561.3h0M89.6 500.9h0M73.8 480.8h0M77.4 489.2h0M82.8 489.9h0M74.6 473.9h0M71.7 469.6h0M80.5 483.4h0M76.1 477h0M72.6 467.3h0M95.7 501.9h0M92 495.4h0M79.9 485.3h0M95.8 508.3h0M125.4 538.9h0M118.2 529.9h0M103.7 511.9h0M110.4 522.4h0M96.5 505h0M87.5 496.8h0M140.6 556.4h0M129.2 543.9h0M128.1 549h0M98 512.6h0M135.1 556.3h0M149.6 565.1h0M114.7 525.2h0M133.4 547.4h0M150.5 564.4h0M115.6 537.9h0M112.6 530.2h0M106.4 523.3h0M99.6 511.6h0M96.8 509.8h0M78.6 476.9h0M139.4 548.8h0M151.5 559.2h0M155.2 567.6h0M134.4 550.2h0M107.3 521.2h0M131.1 543.3h0M126.2 546.4h0M129.7 551.2h0M105.2 525.1h0M106.1 516.8h0M76.8 481.8h0M99.9 519.6h0M121.6 539.4h0M103.6 523.9h0M119.6 541.4h0M127.2 546.4h0M153.9 564.6h0M127.3 541.6h0M128.6 541.2h0M116.2 526.7h0M136.8 549.8h0M132 547.3h0M151.7 558.6h0M185.7 583.9h0M158.3 563.4h0M158.9 571.5h0M101.9 513h0M120.3 536.5h0M124.5 542.2h0M138.7 552.3h0M138.4 552.1h0M147 565.7h0M141.3 560.5h0M104.8 526.8h0M122.6 547.8h0M90.5 505.7h0M96.2 508.4h0M88.8 496h0M94 508.5h0M101.8 511.5h0M135.2 550.4h0M111.3 524h0M82.3 490.2h0M137.3 557.3h0M151.6 563.9h0M143.7 553.2h0M112.4 533h0M131.5 543.5h0M197.6 588.5h0M183.4 579.7h0M226.8 603h0M188.1 589.4h0M139.1 555.3h0M128.8 544.8h0M107.4 522h0M145 560.4h0M127.2 539.7h0M141.6 550.4h0M128.8 540.4h0M102.6 516.3h0M140.2 557.6h0M132.2 552.6h0M129.7 545.1h0M148.7 565.6h0M158.3 571.7h0M139.4 549.4h0M141.5 549h0M82.9 481.7h0M94.5 499.7h0M95 505.6h0M139.4 549.3h0M159.9 561.7h0M164.9 570.3h0M146.3 560.4h0M127.3 543h0M139.6 555.8h0M171.1 575.8h0M132.5 547.3h0M143.7 557.9h0M96.7 510.8h0M80.4 486.7h0M117.6 527h0M99 507.8h0M134.9 551.9h0M129.1 545.3h0M102.1 518.8h0M106.1 526.9h0M97.2 514.8h0M83.9 486.2h0M72.7 473h0M99.9 509.9h0M101.4 520.2h0M96.1 504.5h0M114.3 531.7h0M91.8 500.9h0M124.1 544.1h0M154.8 563.9h0M148 558.8h0M131.9 539.1h0M173.1 574.1h0M166.9 572.8h0M140.7 550.4h0M160.8 570.6h0M148.6 557.1h0M128.4 543.7h0M110.3 523.8h0M107.2 519.4h0M164 569h0M102.9 518.1h0M119.2 529.1h0M103.5 511.1h0M118.2 530.7h0M90.5 504.3h0M146 560.7h0M108.5 522h0M133.2 547.6h0M128.5 541.9h0M154.3 567h0M92.1 507.4h0M151.1 566.7h0M133.3 549.3h0M122.8 545.5h0M86.9 496.5h0M113.4 533.3h0M102.5 515.8h0M113.3 524.1h0M79.9 480.2h0M95.2 509.2h0M110.2 522.2h0M175.6 579.7h0M184.2 582.8h0M143.4 552.3h0M120.8 534.3h0M142.4 553.3h0M114.3 533h0M110.8 531.2h0M112.9 526.8h0M158.1 564.8h0M152.7 563h0M169.4 576.1h0M179.8 583.8h0M133.5 544.6h0M150.1 558.8h0M183.5 581.1h0M143.5 550.4h0M152 558.2h0M170 571.3h0M152.2 558.5h0M118.1 533.9h0M105.6 521h0M98 512.9h0M97.3 508.8h0M119.1 529.9h0M95.5 503h0M94.4 502h0M103.2 508.5h0M81.6 478.5h0M91.2 498.8h0M126.6 549.9h0M116.4 537.2h0M126.8 543.5h0M138.8 549.7h0M110.7 524h0M115.1 527.1h0M163.1 570h0M112.7 524.3h0M115.1 532.5h0M85.6 497.1h0M85.7 495.7h0M100.2 513.9h0M145 561.2h0M160 569.9h0M104.6 524.1h0M121.7 538.2h0M143.6 555.1h0M120.9 532.3h0M98.7 507.5h0M107.9 519.4h0M148.1 558.6h0M122.9 536.2h0M117.5 534.8h0M120.2 534.9h0M113.4 524.5h0M128.9 539.1h0M128.5 540.3h0M128.5 539.9h0M116.2 532.5h0M119 534.4h0M119.9 532.1h0M134.2 553h0M154.5 565.7h0M147.4 561.3h0M121.6 535.6h0M142.5 559.5h0M109.2 526.4h0M110.1 531.4h0M93.5 502.9h0M178.8 581h0M135.1 551.9h0M129.4 546.2h0M80.5 480.1h0M90.9 494.1h0M115.4 530.8h0M55 429h0M78.8 468.3h0M103.8 502.5h0M131 535.3h0M186.9 576.9h0M229 601.7h0M206.9 593.2h0M128 540.6h0M117.7 524.5h0M160.3 563.2h0M199.1 588.3h0M174 575.5h0M120.3 538.2h0M148.6 560.2h0M128.1 540.2h0M128 547.7h0M122.7 541.4h0M149.8 564.3h0M131.1 549.1h0M148 561.8h0M129.6 552.6h0M95.2 517h0M87.6 496.8h0M87.2 489.8h0M130.3 538.5h0M158.4 563.8h0M120.9 531.6h0M81.9 478.7h0M155.9 559.2h0M146.9 553.1h0M86.8 495.1h0M96.6 511.5h0M150 565.5h0M131.1 550.5h0M99.9 513.1h0M134.6 551.1h0M88.1 498.3h0M147.1 558.3h0M91.3 505.9h0M139.6 559h0M133.3 553h0M108.5 529.3h0M117.4 540.2h0M167.4 571.9h0M157.8 566.6h0M154.8 566.4h0M170 579.9h0M179.2 580.1h0M149.2 557.2h0M117.5 533.1h0M110.8 523h0M75 471h0M93.9 503.8h0M149.4 563.3h0M144.1 561h0M113.5 525.2h0M143.7 559h0M90.8 503.8h0M98.1 511.6h0M91.8 503.7h0M131.5 545.1h0M120.7 533.3h0M138.7 549.1h0M131.6 543.8h0M107.9 520.1h0M121.6 532.7h0M78.4 477.9h0M77.4 479.7h0M94.1 509.5h0M156.3 568.3h0M133.4 551.6h0M117.6 532.1h0M136.7 551.2h0M140.4 555.3h0M112.4 529.7h0M114.1 532.1h0M123 536.7h0M141.2 555.9h0M141.2 553.3h0M111.4 525.5h0M151.1 560.8h0M100.6 513.6h0M75.1 472.4h0M93.7 503.1h0M122.4 535.3h0M132.5 548.3h0M143 554.6h0M152.1 564.7h0M132.3 545.1h0M157.1 563.2h0M121 536.9h0M132.8 546.7h0M150 560.5h0M119.3 534.9h0M140 556.2h0M127.9 549.4h0M149.8 561.1h0M124 539.3h0M120.9 538.9h0M120.6 539.4h0M171.8 576h0M128 542h0M148.9 563.3h0M131.4 544.9h0M153.4 563.3h0M143.7 558.4h0M114.5 531.2h0M127.7 545.6h0M126.5 550.3h0M164.3 576.8h0M162.6 574.4h0M169.2 574.7h0M125.4 547.3h0M78.8 481.5h0M144.2 554h0M121.8 536h0M125.7 544.2h0M155.1 567.8h0M137.5 554.9h0M114.1 536.8h0M123.3 532.8h0M85 486.2h0M81.8 472.9h0M94.1 495.7h0M105.4 519.7h0M147.7 562.9h0M144.6 559.2h0M139.5 555.2h0M170.5 572.2h0M129.2 539.8h0M129.1 541.3h0M131.6 544.2h0M128.4 543.4h0M116.7 530.8h0M112.7 530.4h0M97.9 507h0M87.7 497.4h0M98.1 507h0M164.9 568.8h0M132.2 539.2h0M147.2 558.1h0M147.3 560.7h0M129.5 540.3h0M124.9 541h0M112.3 532.1h0M77.7 479h0M110.1 523.1h0M146.8 554.4h0M141 555.1h0M101.3 510h0M148.4 558.3h0M126.6 541.5h0M132.2 549.6h0M131.7 547h0M127.6 543.5h0M127.7 544.4h0M111.9 529.9h0M109.2 524.8h0M124.8 541.9h0M129.3 540.1h0M142.4 555.6h0M144.8 557.5h0M136 554.8h0M160.9 569.5h0M107.3 525.2h0M151.7 567.3h0M139.8 554.8h0M136.1 554.3h0M117.3 534.6h0M111 525.2h0M103.8 521.8h0M103.5 521.2h0M111.9 524.9h0M112.9 533.4h0M150 560.2h0M130.6 543.6h0M104.7 516h0M124.9 540.7h0M115.5 533.4h0M112.8 527.3h0M95.7 510.6h0M93.6 511.6h0M107.9 529.6h0M146.6 562.1h0M165.4 570.6h0M152.4 560.9h0M157.3 565h0M128.7 540.8h0M111.2 521.7h0M129.4 545.5h0M117.1 532.1h0M127.2 541.7h0M169 574.3h0M138.9 555.6h0M111.6 527.9h0M115.8 534h0M131.4 548.8h0M125.4 543.7h0M136.3 551h0M139.5 556.8h0M116.1 529.8h0M147 562.2h0M120 532.3h0M128.5 545.4h0M100.4 514.5h0M128 542.5h0M113.3 531.1h0M116.3 532.1h0M96.6 505.1h0M153 563.6h0M147.2 555.5h0M127.6 540h0M112.1 521.1h0M92.3 499.3h0M87.3 487.7h0M94.6 498.9h0M74.5 477.3h0M73.6 479h0M73.7 469.1h0M85.3 488.4h0M95.4 501.1h0M124.4 536.8h0M137.5 552.3h0M128 541.7h0M174.6 574.7h0M134 544.3h0M174.2 575.4h0M171.6 575.1h0M163.6 567.7h0M97.1 514.4h0M162 570.3h0M120.7 534.1h0M105.6 520.2h0M112 530.5h0M109.8 532.5h0M78 469.5h0M89.9 486.3h0M76.5 464.3h0M59.5 431.9h0M62 455.9h0M82.7 483.2h0M77.6 476.8h0M104.1 520.4h0M152 565h0M116.6 535.3h0M132.2 544.5h0M140 552.6h0M111.7 529.7h0M118 533.1h0M143.3 555.6h0M174.6 579.4h0M170.9 577.4h0M105.1 513.2h0M117.7 529.1h0M94.1 498.4h0M83.7 490h0M138.3 550.5h0M104.9 518.4h0M116.1 530.3h0M124.4 542.7h0M112 524.8h0M155.4 566.9h0M172.5 577.1h0M169.1 574.3h0M120.3 538.5h0M164.7 573h0M125.9 540.7h0M146.7 557.2h0M113.2 528.3h0M122.2 542.4h0M135.8 551h0M135.1 546.9h0M130.6 543.6h0M118 536.2h0M144.8 555h0M156.7 563.2h0M125.2 539h0M116 535.1h0M140.8 549.7h0M151.7 565.4h0M138.3 548.6h0M189.3 583.3h0M191.8 581.1h0M176.1 571h0M158.7 562.1h0M208.3 592.8h0M197.9 585.6h0M177.9 574.6h0M119.1 534.5h0M139.9 552.2h0M123.2 539h0M121.3 541.1h0M118.6 532.2h0M142.6 561.7h0M122.9 541h0M159.6 571.1h0M136.8 550.9h0M96.8 513.4h0M101.4 518.3h0M96.8 514.9h0M113.3 525.7h0M142 552.6h0M160.7 571.9h0M152.3 568.3h0M125.8 551.1h0M155.8 572.6h0M163.1 573.7h0M173.8 574.5h0M194.8 587h0M184.8 583.1h0M103.4 510h0M112.6 523.6h0M90.7 499.2h0M109.9 531h0M117.5 532.9h0M136.5 549.3h0M109.4 529.5h0M104.5 526.8h0M126 544.1h0M138.5 546.7h0M102.8 523.1h0M119.3 532.9h0M116 526h0M103.9 517.7h0M118.5 532.8h0M112.8 529.3h0M113.2 531.2h0M117.5 534h0M102.3 522.5h0M123.7 549.3h0M120.7 542.3h0M114.9 539.1h0M131.2 550.8h0M96.1 509.3h0M119.8 531.7h0M137.8 551.5h0M92 502.2h0M92.2 502.2h0M94.6 499.2h0M148.2 555.8h0M124.2 540.1h0M133.7 547h0M143.1 557.9h0M121 534.7h0M114.3 525.4h0M136 548.7h0M143.1 555.3h0M117.7 530.5h0M106.3 523.9h0M117.4 537.4h0M104.3 517.3h0M113.2 530.3h0M109.8 523.6h0M135.1 551.3h0M150 564.1h0M147.8 559.7h0M136.9 551.7h0M124.7 539.9h0M109 528h0M105.3 517.7h0M96.8 509.2h0M102.9 519h0M170 577.9h0M162.2 563.9h0M114.8 528.7h0M142 556.2h0M163.9 574.8h0M149.3 565.5h0M109.2 533.4h0M91.1 510.4h0M100.2 525.3h0M67.7 467.7h0M107.5 517.5h0M148.5 559h0M125.2 540.9h0M158.2 566.8h0M129.9 546.6h0M104.9 516.6h0M100.2 515.3h0M122 538.9h0M157.1 566.3h0M119.5 533.5h0M166.2 574.1h0M115.9 534.1h0M104.2 520.4h0M125 539.5h0M147.4 553.9h0M192.1 587.4h0M167.6 570.8h0M102.6 519.2h0M115.2 531.5h0M126.7 544.5h0M104.8 510.4h0M121 533.2h0M100.5 513h0M125 541.1h0M119 536.1h0M121.5 538.6h0M129.4 546.1h0M122.2 542.6h0M145.5 558.2h0M135.2 549.4h0M106.1 521.6h0M135.7 551.3h0M162.3 571.8h0M147.3 560.5h0M176.4 580.2h0M171.9 578.2h0M124.3 540.6h0M118.7 533.1h0M115.5 537.7h0M131.2 546.3h0M146.6 558.5h0M161.8 566.5h0M156.7 569.2h0M119.4 535.2h0M108.4 523.9h0M93.2 510h0M84.5 487.7h0M101.2 520.5h0M106.8 526.1h0M106.4 530.2h0M125 543.6h0M107.4 525.7h0M105.2 526.8h0M102.6 516.4h0M127.5 542.3h0M121.2 541.1h0M103.1 518.7h0M113.3 533.8h0M152.7 566.5h0M166.3 570.3h0M126.7 544h0M107.8 526.8h0M117.8 533.9h0M141.7 549.7h0M198.9 585.4h0M210.4 594.8h0M156.5 568.2h0M112.1 526.2h0M143.9 560.2h0M177 580.3h0M141.1 555.6h0M126.1 546.1h0M104.6 521.7h0M141.1 553.5h0M100.7 516.5h0M113.2 534.1h0M106.1 525.3h0M156.7 567.1h0M149.9 562.1h0M168.2 576.7h0M115.7 533.1h0M102.6 522.1h0M136.5 552.2h0M151.7 568.3h0M151 567.4h0M128.4 542.7h0M136.4 547h0M88.7 489.5h0M120.7 530.1h0M133.1 544.5h0M106.6 521.9h0M98.3 511.2h0M129.3 545.7h0M130.2 548.4h0M117.5 531h0M173.5 571.8h0M136 543.4h0M148.1 557.9h0M143.9 553.4h0M79.5 475.6h0M116.6 532.4h0M98 508.3h0M110.3 523.9h0M114 528h0M102.2 517.7h0M111.8 526.5h0M155.8 563.2h0M171.9 572.2h0M167.7 576.7h0M138.2 555.7h0M124.5 542.2h0M95 506.4h0M87.4 487.8h0M152.5 559.2h0M163.7 567.7h0M199.9 592.3h0M186.8 588.9h0M211.2 597.4h0M174.3 575.3h0M124.6 544.7h0M129.6 547.3h0M125.7 543.8h0M131 546.2h0M128.3 546.2h0M165.5 568.8h0M195.6 587.1h0M190.4 584.1h0M173.5 573.4h0M189.8 583.5h0M163.1 569.5h0M155.7 564.5h0M131.1 541.3h0M168.3 573.4h0M141.7 553.4h0M147.6 561.9h0M144 556.6h0M143.9 555h0M155.9 564.3h0M135.1 548.8h0M127.7 545.3h0M101.1 515.9h0M113.9 524.5h0M140.2 551.6h0M129.2 550.6h0M135.8 556.1h0M108 527h0M150.2 563.7h0M168.9 573h0M154 560h0M148.1 561.4h0M119 535.8h0M127 542.2h0M112.5 536.4h0M123.8 543.6h0M129.1 546.7h0M110.3 525.9h0M102.2 519.9h0M140.1 551.5h0M129.9 540.1h0M136.2 551.8h0M125.3 542.8h0M125.1 545.8h0M106.2 520.8h0M104.8 522.2h0M151.7 565h0M153 564.1h0M90.5 496.3h0M101.4 515.2h0M89.5 496.3h0M79.5 478.8h0M104.3 514.4h0M118.3 533.3h0M178.5 581.8h0M172.3 577h0M123.3 536.5h0M149.4 559.3h0M169.3 573.3h0M171.2 578.2h0M160.7 571.9h0M170.1 575.9h0M124.6 537.7h0M136.8 550.1h0M140.7 554.6h0M152.8 563.7h0M123.9 535.2h0M106.2 516.2h0M137.4 552h0M115.9 530.8h0M147.3 555.1h0M199.1 592.4h0M144.8 555h0M107.6 528h0M109.2 527.1h0M123.6 544h0M160.1 572h0M123.9 547h0M126.5 543.6h0M129.4 549.5h0M153.5 564.2h0M174 576h0M186.9 586.3h0M152.7 564.6h0M150.8 561.7h0M151.3 561.4h0M125.4 536.8h0M155 565.6h0M139.9 550.4h0M184.7 583h0M174.1 577.6h0M149.6 559.4h0M144.9 552.8h0M146.6 557h0M150.5 558.2h0M186.2 578.5h0M145.9 551.9h0M152 562h0M127.6 546.4h0M108.8 522.9h0M130.9 544.2h0M112.1 526.2h0M100.2 509.2h0M122.4 534.5h0M149.9 558.3h0M138.3 544.4h0M133 549.2h0M114.4 533.3h0M94 503.3h0M101.3 512.8h0M95.4 503.9h0M137.9 549.4h0M106 523h0M134 548.3h0M164.7 570.1h0M136.6 548.8h0M168.2 572.3h0M116.2 524.6h0M121.6 529.7h0M131.3 541.4h0M103.3 522.8h0M104.9 522.3h0M117.4 532.9h0M116 528.2h0M146 557.1h0M133.7 548.8h0M131.4 544.7h0M154.8 567.8h0M184.3 587.6h0M155.7 562.6h0M150 559.4h0M167.1 570.8h0M194 587.6h0M170.4 575.8h0M157 567.1h0M184.3 587.4h0M174.8 580.4h0M154.1 567.7h0M131.3 547.7h0M131.3 545.2h0M128 546.5h0M127 547h0M124.6 541.6h0M124.2 540.4h0M128.7 546.5h0M130.3 546.9h0M108.7 522.8h0M126.1 542h0M126 541.3h0M98.1 505.7h0M112.9 526.5h0M137 550.4h0M104.7 523.3h0M145.5 562.3h0M120.5 535h0M105.4 516.1h0M128.5 544.5h0M93.1 503.6h0M93.9 508.4h0M126.1 546.2h0M103.4 517.1h0M118.1 529.7h0M135.1 547.4h0M135.9 550.3h0M140.7 550.7h0M160.6 571.2h0M145.1 559.2h0M166.6 575.5h0M138.3 556.7h0M148.3 562.1h0M159.8 570.5h0M110.1 531.2h0M131.9 551.7h0M149.7 563.5h0M149.8 563.7h0M96.3 509.9h0M136.4 550.8h0M102.7 516.5h0M129.1 545.6h0M119.4 535h0M138.3 557.6h0M96 515.2h0M106.4 526.5h0M108.4 529h0M122.2 540.5h0M130.5 544.9h0M93.2 502.4h0M85 490.7h0M97.5 507.2h0M111.1 528.1h0M125.2 539.7h0M137 551.5h0M138.8 550.8h0M125.8 545.1h0M141.3 556.1h0M145.6 561.2h0M136.5 546.8h0M94.4 504h0M132.1 543.9h0M89.9 497.1h0M80.7 485.1h0M127.7 547.8h0M135.9 549h0M172.2 571.7h0M128.6 538.2h0M116.5 533.9h0M154 566.9h0M134 548.9h0M91.9 499.6h0M110.9 520.2h0M135 548.1h0M113.9 527.8h0M103.6 522.1h0M113.1 525.4h0M141 552.2h0M154.1 562.6h0M135.2 548.2h0M126.5 540.5h0M145.8 559.1h0M143.7 555.8h0M127.5 540h0M105.9 521.9h0M102.1 519.6h0M108.1 526.5h0M137.7 554.2h0M176.5 577.9h0M168.8 574.3h0M156.6 563.2h0M118.1 533.9h0M93.4 506h0M100.7 515.6h0M112.6 525.3h0M118.2 528.1h0M185.8 583.4h0M168.5 574.9h0M198.4 591.8h0M178.4 575.5h0M156.9 564.4h0M144.9 557.5h0M123.3 542.4h0M133.5 551.4h0M136.5 552.5h0M143.8 560.9h0M156.7 566.2h0M108.8 528.7h0M152.1 565.2h0M127.5 548.2h0M117.5 537.2h0M107.3 523.1h0M137.1 548.4h0M134.7 548h0M124.7 541.4h0M122 540.8h0M117.1 533.9h0M116.6 536.2h0M145.9 561.6h0M129.4 549h0M139.5 554.5h0M121.6 542.3h0M106.5 524.8h0M124.5 538.7h0M133.5 543.9h0M156.5 568.4h0M143.7 559.2h0M143.6 558.4h0M92.9 501.2h0M128.9 542h0M100.7 515.5h0M110.8 525.7h0M138.1 555.1h0M122.8 538.3h0M136 551.3h0M174.3 577.8h0M139.1 551.8h0M153 565.1h0M117.1 531.3h0M156.5 569.8h0M110.6 528.6h0M106.7 525.1h0M118.3 531.3h0M140.4 554.1h0M133.8 547.7h0M102 515.4h0M121.9 543.8h0M126.4 540.3h0M134.5 549.2h0M134.9 549.5h0M110.1 526.3h0M117 532.6h0M106.4 519.3h0M131.2 546.7h0M108.8 527.5h0M121.3 543.4h0M138.2 555.4h0M134.7 551.2h0M153.3 566.8h0M144.1 554.6h0M141.2 553.4h0M143.7 560.8h0M148.3 560.5h0M116.8 536.9h0M107.9 518.6h0M108 517h0M120.1 536.6h0M106.1 527.5h0M154.6 570.4h0M166.6 575h0M109.5 525.7h0M81.9 490.9h0M95.5 511.8h0M111.1 525.5h0M106.4 523.7h0M140.1 552.4h0M121.3 535.7h0M132.9 547.1h0M111.6 529.9h0M121 544.6h0M109.3 528.1h0M78.2 479.3h0M76.5 467.8h0M80.1 475.3h0M96.5 502.3h0M121.2 523.7h0M72.6 451.8h0M71 452.5h0M67.9 450.5h0M65.8 449.5h0M83.2 479.6h0M95 508.3h0M107.2 524.2h0M99.5 509.8h0M97.8 512.4h0M131.3 551.8h0M130.7 547.7h0M110.4 528.5h0M118.8 532.5h0M114.9 533.2h0M132.5 546.9h0M133.2 549.9h0M176.6 579.5h0M158 566.4h0M169.6 578.2h0M153.3 563.5h0M118.1 535.8h0M111.4 533.8h0M147.2 563.3h0M128.6 546.7h0M123.5 542.4h0M134.8 558.1h0M104.8 525.4h0M140.3 556.3h0M133.4 547.4h0M138.4 555.5h0M143 555.3h0M130.4 542.2h0M118.1 529.6h0M146.2 557.3h0M142.1 555.7h0M106.4 526.2h0M92.7 510.4h0M103 515.5h0M97.3 507.8h0M130.1 543.7h0M161.1 571.3h0M98 511.1h0M134.4 547.1h0M135.9 551.3h0M126.4 543.1h0M148.8 563.3h0M127 543.2h0M135.9 550.5h0M104 521.5h0M143.5 559.5h0M134.7 553.6h0M140.2 556.9h0M119 537.5h0M94.9 511.7h0M144.5 558.3h0M88.1 498.8h0M71.9 470.7h0M74.7 471.6h0M106.4 516.7h0M178.1 577.3h0M156.3 567.7h0M118.1 533.7h0M97.9 510.7h0M121.7 536.8h0M105.4 516.5h0M115.1 538.5h0M117.6 539.9h0M136 554h0M130 547.3h0M99.5 514.8h0M143.1 555h0M153.5 563.2h0M155.5 567.1h0M136.7 557.7h0M138.8 552.2h0M112.6 526.8h0M138.5 552.2h0M150.8 560h0M130.7 550.1h0M114.2 534.2h0M137.3 555h0M123.4 537.7h0M112.2 533.7h0M96.7 513.9h0M131.7 547.2h0M117.9 532.6h0M111.7 524.7h0M101.4 511.2h0M126.9 539.8h0M125.4 540.8h0M124 535.8h0M136.6 544.6h0M109 516.4h0M91.9 497.4h0M93.2 496.8h0M134.4 547.5h0M118 536h0M90.5 502.7h0M75.5 471.2h0M65.8 450.4h0M68 451.8h0M91.2 493.2h0M99.6 508.2h0M92.9 496.3h0M107.8 516h0M93.2 490.8h0M137.3 548.5h0M112.6 520.4h0M135 548.1h0M149.3 559.6h0M160.1 566.7h0M160.8 570.4h0M177.5 582.2h0M135.2 547.9h0M115.9 527.2h0M123.9 536.8h0M133 545.5h0M127.8 536.2h0M204.4 590.3h0M165.1 568.8h0M114.6 532.5h0M132.8 543.8h0M147 561.2h0M112.8 523.8h0M110.5 529.5h0M128.4 549h0M119.8 535.5h0M133.8 549.9h0M163.5 569h0M150.2 562.3h0M129.2 542.1h0M138.1 549.7h0M128.6 546.4h0M120.2 536.5h0M127.6 544.7h0M118.9 536.5h0M129.7 548.6h0M142.4 560.1h0M128.2 547.1h0M123.5 542.4h0M162.3 571.4h0M149.1 556.9h0M167.8 572.9h0M159.2 569.3h0M134.6 550.8h0M123.8 544.3h0M167.5 572.9h0M178.9 578.9h0M137.8 556.2h0M177.3 580h0M136.9 546.9h0M153.8 566.3h0M143.2 555h0M115.6 538.5h0M95 507.3h0M101.7 520.1h0M131.5 542h0M183.4 584.5h0M104.4 520.6h0M88.6 493.1h0M119.3 535h0M147 557h0M148.7 558h0M113.7 525.1h0M115.8 533.2h0M110.8 525.6h0M114.4 526.1h0M105.7 522.9h0M124 538.3h0M98.3 512.3h0M122.8 532.7h0M98.2 504.2h0M107.3 524h0M74.1 470.1h0M71.1 458.4h0M75.8 471.3h0M80 479.7h0M142.8 559.3h0M121.2 536.3h0M131.8 545.5h0M147.5 557.3h0M104.1 518.6h0M113 527.7h0M122.1 541.1h0M97.8 515.9h0M84.1 497.5h0M110.2 530.1h0M130.1 551.2h0M176.7 578.2h0M181.7 582.2h0M132.4 543.6h0M130 542.3h0M110.1 525.3h0M90.6 505h0M100.7 514.3h0M105.6 521h0M99 511.5h0M121.2 537.1h0M127.6 539.6h0M122.8 533.5h0M103.1 510.2h0M154.1 564.6h0M113.4 528.7h0M118.2 537.2h0M129.4 544.7h0M123.1 534.9h0M107.1 513.9h0M132.6 545h0M102.7 519.8h0M112.7 527.6h0M118.4 541h0M135.6 550.5h0M126.5 541.3h0M117.2 530.8h0M93.9 502.2h0M101.9 515.2h0M121.7 540h0M140.5 557.7h0M123.9 538.5h0M105.3 521.8h0M76.9 480.1h0M79.4 477.4h0M101.7 512.5h0M91.5 497.8h0M97 503.5h0M72 465.9h0M110.1 525h0M117.7 535.9h0M147.2 560.2h0M123.3 535.6h0M128.9 542.3h0M69.5 465.2h0M103.4 518.8h0M88.4 503.1h0M93.1 508.8h0M128.3 540.1h0M143.9 557.4h0M107.1 526.8h0M95.9 514.7h0M97.2 507.9h0M121.2 537.6h0M94.8 503.5h0M179.2 581.2h0M121.2 537.1h0M140.8 555.9h0M92.1 501.4h0M129.9 542.8h0M127.6 543.2h0M132.7 549.3h0M147.2 561.3h0M133.7 550.8h0M115.7 531.2h0M88.1 497h0M160.3 566.8h0M162.6 567.8h0M128 541.8h0M102.9 515.1h0M154.8 565.8h0M110.2 521.3h0M93.1 502.9h0M141.1 552.6h0M129.5 544.3h0M122.3 544.3h0M133.1 551.5h0M131.9 547.3h0M157.3 568.6h0M136 552.5h0M97.8 513.8h0M102.2 519.5h0M117 538h0M93.9 511.7h0M110.1 528.8h0M108.8 528.2h0M97.6 514.8h0M143.4 556.1h0M128.7 543.1h0M153.2 565.9h0M145.8 556.6h0M122.7 536.5h0M153.6 557.2h0M159.7 561.2h0M203.6 586.8h0M190.9 582.9h0M188.9 586h0M165.5 572h0M209.5 595.4h0M172.7 570.6h0M173.9 575.5h0M144.4 557.2h0M146.7 551.4h0M163.7 569.9h0M99.8 511.7h0M114 530.3h0M133.5 547.1h0M135.7 548.2h0M139.6 548.9h0M143.5 552.5h0M117.6 532.2h0M138.6 550h0M150.2 564.6h0M132.8 549.9h0M154.9 567.6h0M95.4 504h0M99.5 507.4h0M69.2 463.5h0M91.1 493.7h0M93.2 498.2h0M81.8 491.8h0M133.6 545.1h0M132 549.3h0M169.3 569.9h0M138.5 555.7h0M141.7 555.4h0M92.5 502.4h0M143 554.7h0M96.5 499.7h0M119.9 535h0M110.5 523.2h0M82.3 490.5h0M117 537.7h0M114 534.6h0M128 544.9h0M111.2 525.8h0M127.8 541.9h0M110.5 526.8h0M127.1 547.9h0M128.3 546.1h0M117.8 535h0M129.3 546.8h0M137.2 551.5h0M102.5 515.2h0"/>
<text class="sm-d-label" x="65.1" y="625" font-size="11" text-anchor="middle">0.4</text>
<text class="sm-d-label" x="123" y="625" font-size="11" text-anchor="middle">0.5</text>
<text class="sm-d-label" x="180.8" y="625" font-size="11" text-anchor="middle">0.6</text>
<text class="sm-d-label" x="42" y="601.6" font-size="11" text-anchor="end">0.2</text>
<text class="sm-d-label" x="42" y="539.8" font-size="11" text-anchor="end">0.3</text>
<text class="sm-d-label" x="42" y="478" font-size="11" text-anchor="end">0.4</text>
<rect class="sm-d-panel" x="246" y="422" width="188" height="188"/>
<path class="sm-d-speck" d="M346.8 542.3h0M339.1 530.6h0M335.7 546h0M345.6 557.1h0M344.9 565.8h0M331.3 496.5h0M326.4 539.3h0M311.3 552.2h0M320.4 558.8h0M357.7 581.7h0M300.7 528h0M292.3 523.6h0M298.4 550.9h0M351.2 561.3h0M360.2 500.9h0M346.1 480.8h0M311 489.2h0M317.1 489.9h0M293.7 473.9h0M326.1 469.6h0M345.5 483.4h0M327.8 477h0M328.8 467.3h0M319.1 501.9h0M318.2 495.4h0M306.2 485.3h0M282.1 508.3h0M331.3 538.9h0M380.5 529.9h0M358.4 511.9h0M323.4 522.4h0M340.9 505h0M332.3 496.8h0M324.2 556.4h0M329.8 543.9h0M331 549h0M340.2 512.6h0M348.3 556.3h0M387.2 565.1h0M358 525.2h0M343.1 547.4h0M316.4 564.4h0M337.7 537.9h0M383.2 530.2h0M361.4 523.3h0M301 511.6h0M283.1 509.8h0M305.7 476.9h0M358.1 548.8h0M351 559.2h0M345.5 567.6h0M321 550.2h0M338.9 521.2h0M359.5 543.3h0M352.4 546.4h0M338.3 551.2h0M294.1 525.1h0M310.4 516.8h0M363 481.8h0M377.5 519.6h0M318.3 539.4h0M369.4 523.9h0M349.6 541.4h0M347.2 546.4h0M332.2 564.6h0M357.8 541.6h0M332.2 541.2h0M368.2 526.7h0M376.8 549.8h0M364.1 547.3h0M342.9 558.6h0M326.8 583.9h0M338.1 563.4h0M373.8 571.5h0M313.8 513h0M317.3 536.5h0M350.8 542.2h0M363 552.3h0M373.4 552.1h0M350.1 565.7h0M399.1 560.5h0M394.3 526.8h0M376 547.8h0M383.4 505.7h0M390.9 508.4h0M375.1 496h0M348.9 508.5h0M353.2 511.5h0M382.2 550.4h0M367.4 524h0M314.8 490.2h0M384.2 557.3h0M392.5 563.9h0M368.9 553.2h0M346.4 533h0M354.4 543.5h0M383 588.5h0M378.8 579.7h0M368.6 603h0M364.5 589.4h0M336.1 555.3h0M366.6 544.8h0M355.4 522h0M358.3 560.4h0M385.7 539.7h0M349 550.4h0M311.4 540.4h0M308.1 516.3h0M343.5 557.6h0M369 552.6h0M406 545.1h0M400.7 565.6h0M365.2 571.7h0M397.1 549.4h0M359.8 549h0M333.5 481.7h0M334.8 499.7h0M304 505.6h0M335.2 549.3h0M296.5 561.7h0M320.4 570.3h0M318.9 560.4h0M331.6 543h0M355.7 555.8h0M388 575.8h0M394.3 547.3h0M367.4 557.9h0M362.8 510.8h0M324.9 486.7h0M346.2 527h0M329 507.8h0M332.9 551.9h0M328.6 545.3h0M320.2 518.8h0M354.2 526.9h0M325.2 514.8h0M296.1 486.2h0M284.4 473h0M361 509.9h0M316.7 520.2h0M374.4 504.5h0M370.1 531.7h0M330.3 500.9h0M332 544.1h0M365.2 563.9h0M395.9 558.8h0M334.3 539.1h0M349 574.1h0M355.7 572.8h0M318 550.4h0M291.3 570.6h0M334.6 557.1h0M325.2 543.7h0M328.5 523.8h0M337.4 519.4h0M348.3 569h0M316.4 518.1h0M366.6 529.1h0M344.5 511.1h0M307 530.7h0M332.4 504.3h0M411.1 560.7h0M334 522h0M376.6 547.6h0M359.4 541.9h0M331.4 567h0M305.8 507.4h0M337 566.7h0M356.6 549.3h0M372.8 545.5h0M357.1 496.5h0M383.4 533.3h0M385.4 515.8h0M381.6 524.1h0M342.9 480.2h0M374.9 509.2h0M386.9 522.2h0M419.9 579.7h0M399.4 582.8h0M356.5 552.3h0M314.3 534.3h0M331.6 553.3h0M297.4 533h0M312 531.2h0M314.5 526.8h0M342.9 564.8h0M340.7 563h0M341.6 576.1h0M368.8 583.8h0M382.8 544.6h0M387.9 558.8h0M385 581.1h0M367.7 550.4h0M336.3 558.2h0M330.9 571.3h0M360.2 558.5h0M329.9 533.9h0M342.6 521h0M320.3 512.9h0M337.4 508.8h0M338.8 529.9h0M343.1 503h0M346.1 502h0M344 508.5h0M295.2 478.5h0M325.2 498.8h0M337.4 549.9h0M351.8 537.2h0M356.2 543.5h0M347.3 549.7h0M359.4 524h0M326.7 527.1h0M338.9 570h0M364.4 524.3h0M357.4 532.5h0M344.1 497.1h0M346.4 495.7h0M355.9 513.9h0M334.4 561.2h0M319.9 569.9h0M323.7 524.1h0M338.2 538.2h0M334.9 555.1h0M315.2 532.3h0M314.2 507.5h0M325.8 519.4h0M333 558.6h0M338.5 536.2h0M336.4 534.8h0M335.1 534.9h0M337.1 524.5h0M333.8 539.1h0M326.3 540.3h0M343.3 539.9h0M300.8 532.5h0M302.3 534.4h0M362.6 532.1h0M360 553h0M395 565.7h0M350.7 561.3h0M368.8 535.6h0M364.7 559.5h0M371.3 526.4h0M379.4 531.4h0M371.3 502.9h0M361.6 581h0M302 551.9h0M298.4 546.2h0M322.8 480.1h0M353.9 494.1h0M347.3 530.8h0M296.4 429h0M346.7 468.3h0M377.3 502.5h0M381 535.3h0M333 576.9h0M397.1 601.7h0M375.7 593.2h0M334.4 540.6h0M334.1 524.5h0M374.2 563.2h0M360.8 588.3h0M356.8 575.5h0M321.5 538.2h0M326.6 560.2h0M333.2 540.2h0M349.3 547.7h0M358.1 541.4h0M380.3 564.3h0M361.6 549.1h0M371.8 561.8h0M386.2 552.6h0M360.3 517h0M366.8 496.8h0M364.4 489.8h0M378.1 538.5h0M364.4 563.8h0M378.6 531.6h0M302 478.7h0M304 559.2h0M337.9 553.1h0M315.6 495.1h0M331.9 511.5h0M378 565.5h0M382.1 550.5h0M362.9 513.1h0M345.7 551.1h0M342.3 498.3h0M396.1 558.3h0M334.6 505.9h0M387.3 559h0M374.3 553h0M369 529.3h0M372.1 540.2h0M366 571.9h0M357 566.6h0M387.7 566.4h0M392.4 579.9h0M427 580.1h0M411.7 557.2h0M371.8 533.1h0M355.2 523h0M337.9 471h0M333.3 503.8h0M339.7 563.3h0M359 561h0M366.2 525.2h0M389.8 559h0M350.2 503.8h0M368.2 511.6h0M341.4 503.7h0M320.2 545.1h0M360.6 533.3h0M342.9 549.1h0M373.9 543.8h0M377.4 520.1h0M407.4 532.7h0M372.9 477.9h0M335.4 479.7h0M329.7 509.5h0M376.6 568.3h0M363.2 551.6h0M338.5 532.1h0M358.9 551.2h0M361.3 555.3h0M336.1 529.7h0M354.3 532.1h0M332.5 536.7h0M349.5 555.9h0M353.1 553.3h0M335.2 525.5h0M375.6 560.8h0M331.3 513.6h0M341.6 472.4h0M374 503.1h0M376.1 535.3h0M387.3 548.3h0M381.1 554.6h0M347.9 564.7h0M326.1 545.1h0M362.8 563.2h0M380.6 536.9h0M371.5 546.7h0M381.3 560.5h0M347.3 534.9h0M325.5 556.2h0M319.1 549.4h0M308.4 561.1h0M366.7 539.3h0M365.1 538.9h0M321.7 539.4h0M370.7 576h0M382.3 542h0M367.4 563.3h0M350.3 544.9h0M338.4 563.3h0M324 558.4h0M313.5 531.2h0M351.6 545.6h0M344.5 550.3h0M363.5 576.8h0M295 574.4h0M279.9 574.7h0M323.8 547.3h0M319.1 481.5h0M393.2 554h0M327.1 536h0M352.2 544.2h0M352.4 567.8h0M359.1 554.9h0M370.4 536.8h0M329.6 532.8h0M346.1 486.2h0M318.7 472.9h0M302.2 495.7h0M290.7 519.7h0M305.6 562.9h0M358.2 559.2h0M362.8 555.2h0M354.5 572.2h0M349.9 539.8h0M334.7 541.3h0M322.7 544.2h0M317.2 543.4h0M330.4 530.8h0M311.6 530.4h0M297.3 507h0M316.2 497.4h0M327.4 507h0M346.5 568.8h0M348.9 539.2h0M352.8 558.1h0M380.1 560.7h0M358 540.3h0M317.7 541h0M330.1 532.1h0M324.9 479h0M368.5 523.1h0M366.6 554.4h0M391.3 555.1h0M381.8 510h0M341.7 558.3h0M339.4 541.5h0M340.4 549.6h0M346.5 547h0M357 543.5h0M362.2 544.4h0M349.6 529.9h0M363.2 524.8h0M353.9 541.9h0M375.5 540.1h0M366.2 555.6h0M335.7 557.5h0M322.4 554.8h0M329.7 569.5h0M331 525.2h0M328.4 567.3h0M351.9 554.8h0M317.5 554.3h0M294.5 534.6h0M312.8 525.2h0M322.7 521.8h0M343.6 521.2h0M305.6 524.9h0M339.7 533.4h0M351.7 560.2h0M341.7 543.6h0M364.8 516h0M368.8 540.7h0M336 533.4h0M347 527.3h0M312.8 510.6h0M331.6 511.6h0M383.4 529.6h0M373.1 562.1h0M366.6 570.6h0M354.8 560.9h0M371.6 565h0M364.6 540.8h0M331 521.7h0M327.9 545.5h0M354.4 532.1h0M368.3 541.7h0M346 574.3h0M338.9 555.6h0M350 527.9h0M326.2 534h0M359.7 548.8h0M367.2 543.7h0M348.1 551h0M362.1 556.8h0M371.2 529.8h0M365.2 562.2h0M361.7 532.3h0M367.6 545.4h0M329.1 514.5h0M355.2 542.5h0M353.6 531.1h0M363.4 532.1h0M360.3 505.1h0M328.8 563.6h0M374 555.5h0M309.3 540h0M347.3 521.1h0M315.5 499.3h0M337.7 487.7h0M285.9 498.9h0M315 477.3h0M330.3 479h0M322.1 469.1h0M339.6 488.4h0M346.1 501.1h0M324.6 536.8h0M350.7 552.3h0M301.2 541.7h0M331 574.7h0M349.7 544.3h0M372.8 575.4h0M369.4 575.1h0M342.2 567.7h0M343.3 514.4h0M357 570.3h0M340.3 534.1h0M326.9 520.2h0M317.3 530.5h0M339.3 532.5h0M319.7 469.5h0M307.7 486.3h0M303.2 464.3h0M305.9 431.9h0M290.5 455.9h0M291.3 483.2h0M296.4 476.8h0M300.8 520.4h0M322.8 565h0M318.4 535.3h0M313.1 544.5h0M330.2 552.6h0M352.8 529.7h0M346.5 533.1h0M361.2 555.6h0M373 579.4h0M363.9 577.4h0M342 513.2h0M346.2 529.1h0M345.6 498.4h0M360.2 490h0M373.4 550.5h0M377.8 518.4h0M392.6 530.3h0M367.2 542.7h0M354.4 524.8h0M384.8 566.9h0M337.2 577.1h0M316.9 574.3h0M300.6 538.5h0M331.3 573h0M318.4 540.7h0M358.7 557.2h0M338.3 528.3h0M337.2 542.4h0M383.7 551h0M340.3 546.9h0M339.5 543.6h0M330.2 536.2h0M350.7 555h0M330.2 563.2h0M314.7 539h0M385.7 535.1h0M356.2 549.7h0M353.8 565.4h0M318.6 548.6h0M304.9 583.3h0M377.3 581.1h0M375.9 571h0M401.1 562.1h0M395.4 592.8h0M373.9 585.6h0M386.6 574.6h0M383.7 534.5h0M361.4 552.2h0M361.5 539h0M348.5 541.1h0M357.5 532.2h0M367.6 561.7h0M361.3 541h0M370.8 571.1h0M361.3 550.9h0M363.5 513.4h0M369.2 518.3h0M382.6 514.9h0M374.9 525.7h0M376.5 552.6h0M385.2 571.9h0M321.7 568.3h0M347.2 551.1h0M326.9 572.6h0M308.6 573.7h0M299.7 574.5h0M338 587h0M346.3 583.1h0M357.2 510h0M319.4 523.6h0M344.6 499.2h0M342.9 531h0M376.2 532.9h0M395.1 549.3h0M380.9 529.5h0M406.5 526.8h0M394.2 544.1h0M353.9 546.7h0M340.2 523.1h0M386.4 532.9h0M377.8 526h0M349.7 517.7h0M319.5 532.8h0M340 529.3h0M352.1 531.2h0M327.1 534h0M382.5 522.5h0M354.8 549.3h0M368.6 542.3h0M403.6 539.1h0M414.1 550.8h0M392.7 509.3h0M377.1 531.7h0M353.2 551.5h0M360.9 502.2h0M364.7 502.2h0M350.8 499.2h0M367 555.8h0M388.3 540.1h0M377.6 547h0M352.8 557.9h0M334.5 534.7h0M337.6 525.4h0M322 548.7h0M362.5 555.3h0M320.1 530.5h0M345.4 523.9h0M362.3 537.4h0M363.9 517.3h0M374.6 530.3h0M371.9 523.6h0M351.3 551.3h0M365.2 564.1h0M361.4 559.7h0M384.3 551.7h0M374 539.9h0M350.7 528h0M353.7 517.7h0M359.4 509.2h0M363.1 519h0M360.1 577.9h0M344.2 563.9h0M297.1 528.7h0M305.6 556.2h0M336.3 574.8h0M391.2 565.5h0M354 533.4h0M304.9 510.4h0M338.7 525.3h0M323.5 467.7h0M376.4 517.5h0M384.3 559h0M364.2 540.9h0M409.9 566.8h0M376.7 546.6h0M332.1 516.6h0M323.2 515.3h0M298.6 538.9h0M335.2 566.3h0M334.1 533.5h0M369.6 574.1h0M348.8 534.1h0M373.9 520.4h0M335.5 539.5h0M342.2 553.9h0M366.3 587.4h0M341.4 570.8h0M333.3 519.2h0M349.4 531.5h0M346.5 544.5h0M327.2 510.4h0M311.7 533.2h0M288.8 513h0M311.8 541.1h0M312.7 536.1h0M315 538.6h0M371.1 546.1h0M375.6 542.6h0M346.9 558.2h0M320.7 549.4h0M366.4 521.6h0M352.7 551.3h0M369.6 571.8h0M332 560.5h0M376.7 580.2h0M377.7 578.2h0M389.8 540.6h0M396.2 533.1h0M388.5 537.7h0M373.6 546.3h0M360.9 558.5h0M345.2 566.5h0M355.1 569.2h0M321.3 535.2h0M319.1 523.9h0M296.2 510h0M295.2 487.7h0M370.9 520.5h0M334.4 526.1h0M348.6 530.2h0M282 543.6h0M303 525.7h0M305.4 526.8h0M331 516.4h0M361.5 542.3h0M349.1 541.1h0M344.5 518.7h0M342.1 533.8h0M368.4 566.5h0M349.9 570.3h0M324.1 544h0M347.9 526.8h0M335.2 533.9h0M345.6 549.7h0M366.1 585.4h0M381.7 594.8h0M385.7 568.2h0M347.9 526.2h0M351.5 560.2h0M336.1 580.3h0M339.5 555.6h0M397 546.1h0M336.7 521.7h0M339.9 553.5h0M319.4 516.5h0M375.6 534.1h0M372.3 525.3h0M385.6 567.1h0M375.7 562.1h0M356.9 576.7h0M404.5 533.1h0M386 522.1h0M408.7 552.2h0M373.6 568.3h0M347.8 567.4h0M378.9 542.7h0M364.2 547h0M338.8 489.5h0M313.2 530.1h0M313.1 544.5h0M290.6 521.9h0M311.3 511.2h0M346.4 545.7h0M335.3 548.4h0M366.4 531h0M353.8 571.8h0M323.4 543.4h0M323 557.9h0M341.7 553.4h0M336.3 475.6h0M335.4 532.4h0M349.7 508.3h0M338.7 523.9h0M340.9 528h0M336.1 517.7h0M358.9 526.5h0M361.6 563.2h0M358.9 572.2h0M385.4 576.7h0M399.1 555.7h0M410.4 542.2h0M380.3 506.4h0M317 487.8h0M366 559.2h0M342 567.7h0M352.4 592.3h0M374.2 588.9h0M357 597.4h0M312.2 575.3h0M389.1 544.7h0M384.5 547.3h0M317.2 543.8h0M333.3 546.2h0M334.1 546.2h0M363 568.8h0M370.7 587.1h0M382.2 584.1h0M381.8 573.4h0M421.8 583.5h0M373.2 569.5h0M369.9 564.5h0M325 541.3h0M322.8 573.4h0M349.7 553.4h0M356.1 561.9h0M376.6 556.6h0M356.4 555h0M350.7 564.3h0M334.4 548.8h0M334.9 545.3h0M320.8 515.9h0M343.6 524.5h0M311.1 551.6h0M331 550.6h0M331.9 556.1h0M330.1 527h0M321.5 563.7h0M333.6 573h0M326.5 560h0M327.6 561.4h0M320 535.8h0M327.5 542.2h0M326.2 536.4h0M283.5 543.6h0M297 546.7h0M302.1 525.9h0M357.5 519.9h0M349.6 551.5h0M344 540.1h0M328.8 551.8h0M333 542.8h0M336.8 545.8h0M319.7 520.8h0M328 522.2h0M332.1 565h0M333.5 564.1h0M309.9 496.3h0M311.5 515.2h0M297.2 496.3h0M277.5 478.8h0M352 514.4h0M356.7 533.3h0M360.6 581.8h0M365.3 577h0M313.2 536.5h0M329.2 559.3h0M345.8 573.3h0M354.3 578.2h0M381.2 571.9h0M359.2 575.9h0M331.3 537.7h0M364.8 550.1h0M362.1 554.6h0M321.1 563.7h0M326.3 535.2h0M333.9 516.2h0M383.8 552h0M327.8 530.8h0M354.3 555.1h0M336.4 592.4h0M337.7 555h0M341.2 528h0M367.6 527.1h0M362.7 544h0M371.5 572h0M329.8 547h0M354.5 543.6h0M355.7 549.5h0M366.3 564.2h0M336.5 576h0M342.6 586.3h0M325 564.6h0M346.5 561.7h0M339.9 561.4h0M317.2 536.8h0M326.9 565.6h0M353.8 550.4h0M359.6 583h0M370 577.6h0M348.9 559.4h0M357.6 552.8h0M350.6 557h0M344 558.2h0M328.2 578.5h0M330.7 551.9h0M296.4 562h0M324.7 546.4h0M326.1 522.9h0M326.1 544.2h0M383.3 526.2h0M372.8 509.2h0M376.8 534.5h0M352.4 558.3h0M321 544.4h0M324.3 549.2h0M306.2 533.3h0M306.8 503.3h0M304.7 512.8h0M296 503.9h0M318.6 549.4h0M286.9 523h0M285.7 548.3h0M313.7 570.1h0M300.1 548.8h0M322.5 572.3h0M342.7 524.6h0M315.7 529.7h0M332.6 541.4h0M357.8 522.8h0M316.6 522.3h0M337.2 532.9h0M369.2 528.2h0M381 557.1h0M359.4 548.8h0M354.2 544.7h0M341 567.8h0M363.9 587.6h0M349.7 562.6h0M372.6 559.4h0M356.7 570.8h0M379.6 587.6h0M363.2 575.8h0M342 567.1h0M358 587.4h0M359.7 580.4h0M361.8 567.7h0M344.7 547.7h0M359.7 545.2h0M330.7 546.5h0M358.7 547h0M333.8 541.6h0M324.7 540.4h0M332.3 546.5h0M322.3 546.9h0M352.9 522.8h0M362.5 542h0M334.2 541.3h0M302.2 505.7h0M356.2 526.5h0M371.2 550.4h0M347.5 523.3h0M363.1 562.3h0M350.4 535h0M318.2 516.1h0M300.9 544.5h0M325.8 503.6h0M341.2 508.4h0M320.5 546.2h0M304.9 517.1h0M348.2 529.7h0M364.7 547.4h0M341.8 550.3h0M333 550.7h0M384.8 571.2h0M336.2 559.2h0M356.4 575.5h0M344.5 556.7h0M347.3 562.1h0M378.8 570.5h0M324.8 531.2h0M314.1 551.7h0M313.3 563.5h0M346.3 563.7h0M309.2 509.9h0M318.7 550.8h0M342.4 516.5h0M312.9 545.6h0M324.7 535h0M322.9 557.6h0M334.7 515.2h0M334.2 526.5h0M286 529h0M302.3 540.5h0M345.2 544.9h0M318.5 502.4h0M315 490.7h0M302.3 507.2h0M298.8 528.1h0M342.3 539.7h0M365.2 551.5h0M368.8 550.8h0M312.5 545.1h0M326.9 556.1h0M346.3 561.2h0M345.8 546.8h0M327.8 504h0M318.9 543.9h0M342.3 497.1h0M325.9 485.1h0M335.7 547.8h0M321.3 549h0M365 571.7h0M334.4 538.2h0M314.6 533.9h0M346.8 566.9h0M328.5 548.9h0M341.2 499.6h0M317.7 520.2h0M323.4 548.1h0M353.7 527.8h0M354.3 522.1h0M317.9 525.4h0M337.4 552.2h0M353.4 562.6h0M335.3 548.2h0M336.1 540.5h0M368.9 559.1h0M372 555.8h0M343.6 540h0M349.7 521.9h0M309.9 519.6h0M335.7 526.5h0M362.8 554.2h0M369.8 577.9h0M361.7 574.3h0M376.3 563.2h0M331.9 533.9h0M352.8 506h0M343.1 515.6h0M377.3 525.3h0M360.3 528.1h0M395.7 583.4h0M376.2 574.9h0M370.2 591.8h0M350.2 575.5h0M331.9 564.4h0M343.2 557.5h0M354.3 542.4h0M341.3 551.4h0M314.3 552.5h0M361.5 560.9h0M379.7 566.2h0M348.4 528.7h0M345 565.2h0M350.2 548.2h0M318.1 537.2h0M347.5 523.1h0M340.6 548.4h0M320.4 548h0M325 541.4h0M321.2 540.8h0M320.4 533.9h0M313.9 536.2h0M329.2 561.6h0M332 549h0M370.5 554.5h0M352.2 542.3h0M351.1 524.8h0M336.6 538.7h0M334.5 543.9h0M329.7 568.4h0M387.1 559.2h0M387 558.4h0M341.3 501.2h0M338.6 542h0M322.5 515.5h0M413.4 525.7h0M421.8 555.1h0M409.1 538.3h0M380.1 551.3h0M386.6 577.8h0M338.5 551.8h0M384.2 565.1h0M385.3 531.3h0M404.4 569.8h0M330.9 528.6h0M317.7 525.1h0M356.8 531.3h0M373.6 554.1h0M380.9 547.7h0M329 515.4h0M375.2 543.8h0M360.8 540.3h0M345.5 549.2h0M340.7 549.5h0M359.2 526.3h0M363.7 532.6h0M328.7 519.3h0M339 546.7h0M319 527.5h0M344.5 543.4h0M339.2 555.4h0M351.2 551.2h0M343.5 566.8h0M382 554.6h0M343.7 553.4h0M314.3 560.8h0M337.4 560.5h0M353.3 536.9h0M309.4 518.6h0M309.6 517h0M296.7 536.6h0M281.1 527.5h0M343.2 570.4h0M309.8 575h0M284.8 525.7h0M307.2 490.9h0M333.2 511.8h0M317.7 525.5h0M365.7 523.7h0M339.1 552.4h0M332.8 535.7h0M337.5 547.1h0M371.7 529.9h0M348.4 544.6h0M296.6 528.1h0M291.1 479.3h0M305.1 467.8h0M291.8 475.3h0M253 502.3h0M295.8 523.7h0M288.3 451.8h0M275.6 452.5h0M340.6 450.5h0M322.2 449.5h0M328.6 479.6h0M345.6 508.3h0M364 524.2h0M317.9 509.8h0M308.2 512.4h0M330.2 551.8h0M315.3 547.7h0M315.7 528.5h0M347 532.5h0M334.1 533.2h0M375.8 546.9h0M394.6 549.9h0M376.4 579.5h0M384 566.4h0M378.7 578.2h0M376.7 563.5h0M358.8 535.8h0M355.1 533.8h0M384.6 563.3h0M379.5 546.7h0M382.7 542.4h0M365.7 558.1h0M306.1 525.4h0M389.7 556.3h0M320 547.4h0M352.1 555.5h0M380.3 555.3h0M367.4 542.2h0M345.3 529.6h0M321.7 557.3h0M307.4 555.7h0M304.7 526.2h0M344.1 510.4h0M333 515.5h0M331.4 507.8h0M327.3 543.7h0M354.7 571.3h0M324.8 511.1h0M327.2 547.1h0M367.3 551.3h0M346.2 543.1h0M373.6 563.3h0M373.3 543.2h0M367.9 550.5h0M338.7 521.5h0M335.9 559.5h0M316.2 553.6h0M317.7 556.9h0M303.8 537.5h0M347.1 511.7h0M396.3 558.3h0M379.1 498.8h0M328.7 470.7h0M288.5 471.6h0M294.2 516.7h0M331.8 577.3h0M367.5 567.7h0M360.7 533.7h0M317.6 510.7h0M313.3 536.8h0M288.9 516.5h0M323.2 538.5h0M326.5 539.9h0M344.8 554h0M342.1 547.3h0M329.1 514.8h0M366.3 555h0M379.6 563.2h0M333.2 567.1h0M351 557.7h0M338.1 552.2h0M313.8 526.8h0M336.7 552.2h0M372.1 560h0M370 550.1h0M338.8 534.2h0M316 555h0M346.1 537.7h0M322.2 533.7h0M336.4 513.9h0M373.7 547.2h0M368.9 532.6h0M380.1 524.7h0M367.5 511.2h0M337.7 539.8h0M332.7 540.8h0M392.7 535.8h0M365 544.6h0M347.6 516.4h0M390 497.4h0M370.2 496.8h0M379.7 547.5h0M373.3 536h0M346.4 502.7h0M320.8 471.2h0M339.6 450.4h0M312.3 451.8h0M347.3 493.2h0M367.7 508.2h0M301.8 496.3h0M302 516h0M310.5 490.8h0M316.8 548.5h0M293.6 520.4h0M306.8 548.1h0M336.9 559.6h0M341.7 566.7h0M346 570.4h0M367.7 582.2h0M328.4 547.9h0M341.2 527.2h0M350.9 536.8h0M333.8 545.5h0M322.2 536.2h0M352.9 590.3h0M365.8 568.8h0M324.9 532.5h0M365.8 543.8h0M345.4 561.2h0M312.3 523.8h0M321.9 529.5h0M349.4 549h0M338.9 535.5h0M400.7 549.9h0M406 569h0M367.4 562.3h0M374.1 542.1h0M381.7 549.7h0M392.5 546.4h0M379 536.5h0M391.5 544.7h0M370.9 536.5h0M374.8 548.6h0M385.5 560.1h0M322 547.1h0M375.4 542.4h0M370 571.4h0M339.1 556.9h0M312 572.9h0M315.3 569.3h0M282 550.8h0M310.3 544.3h0M333.9 572.9h0M340.2 578.9h0M314.2 556.2h0M343 580h0M362.8 546.9h0M367.1 566.3h0M356.8 555h0M378 538.5h0M371.7 507.3h0M381.4 520.1h0M360.2 542h0M376.3 584.5h0M307.5 520.6h0M310.1 493.1h0M301.1 535h0M319.3 557h0M332.2 558h0M342.3 525.1h0M370.4 533.2h0M331.9 525.6h0M338.4 526.1h0M359.3 522.9h0M362.6 538.3h0M343.3 512.3h0M368.2 532.7h0M355.6 504.2h0M416.2 524h0M379.5 470.1h0M346.4 458.4h0M332.9 471.3h0M352.4 479.7h0M357.8 559.3h0M372.2 536.3h0M373.6 545.5h0M381.2 557.3h0M352.8 518.6h0M343.4 527.7h0M369.3 541.1h0M358.2 515.9h0M344.1 497.5h0M404 530.1h0M418.4 551.2h0M417.7 578.2h0M413.7 582.2h0M419.2 543.6h0M374.6 542.3h0M374.5 525.3h0M315.1 505h0M322.4 514.3h0M327.3 521h0M326.7 511.5h0M324.5 537.1h0M379.9 539.6h0M361.6 533.5h0M344.5 510.2h0M368.3 564.6h0M368.5 528.7h0M385.5 537.2h0M376.4 544.7h0M377 534.9h0M349.6 513.9h0M359.2 545h0M333 519.8h0M396.3 527.6h0M374.2 541h0M398.1 550.5h0M367.2 541.3h0M373.4 530.8h0M344.3 502.2h0M346 515.2h0M386.2 540h0M347.4 557.7h0M326.9 538.5h0M307.4 521.8h0M309.3 480.1h0M286.8 477.4h0M281.3 512.5h0M266.5 497.8h0M279.6 503.5h0M304.7 465.9h0M329.4 525h0M304.7 535.9h0M323 560.2h0M353.5 535.6h0M368.4 542.3h0M325.3 465.2h0M315 518.8h0M309.5 503.1h0M329.2 508.8h0M348.8 540.1h0M389.2 557.4h0M378.3 526.8h0M355.8 514.7h0M326.7 507.9h0M320 537.6h0M310.8 503.5h0M356.1 581.2h0M332 537.1h0M317.9 555.9h0M333.5 501.4h0M362.4 542.8h0M359.1 543.2h0M341.3 549.3h0M365 561.3h0M321.5 550.8h0M293.4 531.2h0M331.1 497h0M351 566.8h0M366.1 567.8h0M339 541.8h0M297.4 515.1h0M331.2 565.8h0M315.2 521.3h0M311.3 502.9h0M329.6 552.6h0M357.8 544.3h0M359.3 544.3h0M347.7 551.5h0M344 547.3h0M351.1 568.6h0M386.6 552.5h0M339.1 513.8h0M335.4 519.5h0M343.1 538h0M335 511.7h0M286.2 528.8h0M314 528.2h0M325.8 514.8h0M332.5 556.1h0M319.7 543.1h0M367.4 565.9h0M360.9 556.6h0M311.6 536.5h0M316.2 557.2h0M334.8 561.2h0M361.8 586.8h0M383.4 582.9h0M413.5 586h0M417 572h0M410.9 595.4h0M398.4 570.6h0M413.5 575.5h0M414.3 557.2h0M347.2 551.4h0M393.6 569.9h0M375.3 511.7h0M363.2 530.3h0M377.1 547.1h0M361.6 548.2h0M381 548.9h0M355.6 552.5h0M365.3 532.2h0M372.7 550h0M352.3 564.6h0M382.9 549.9h0M369.6 567.6h0M361 504h0M335.6 507.4h0M330.1 463.5h0M375 493.7h0M335.4 498.2h0M317.6 491.8h0M377.5 545.1h0M395.1 549.3h0M371.4 569.9h0M355.2 555.7h0M379.8 555.4h0M369.4 502.4h0M386 554.7h0M335.1 499.7h0M367.1 535h0M348.5 523.2h0M333.4 490.5h0M371.8 537.7h0M370 534.6h0M337.5 544.9h0M319.2 525.8h0M335.8 541.9h0M342.8 526.8h0M334.4 547.9h0M314.8 546.1h0M337.2 535h0M348 546.8h0M357.4 551.5h0M333 515.2h0"/>
<text class="sm-d-label" x="291.8" y="625" font-size="11" text-anchor="middle">0.069</text>
<text class="sm-d-label" x="347.5" y="625" font-size="11" text-anchor="middle">0.071</text>
<text class="sm-d-label" x="403.1" y="625" font-size="11" text-anchor="middle">0.073</text>
<rect class="sm-d-panel" x="444" y="422" width="188" height="188"/>
<text class="sm-d-math" x="646" y="522" font-size="17" text-anchor="middle">δ</text>
<path class="sm-d-series sm-d-c1" d="M444,609.9 L445.5,609.8 L447,609.6 L448.4,609.4 L449.9,609.2 L451.4,609 L452.9,608.9 L454.4,608.7 L455.8,608.3 L457.3,607.7 L458.8,606.8 L460.3,605.7 L461.8,604.3 L463.2,602.6 L464.7,600.7 L466.2,598.5 L467.7,596 L469.2,593.3 L470.6,590.1 L472.1,586.2 L473.6,581.3 L475.1,575.1 L476.6,567.8 L478,559.8 L479.5,551.9 L481,544.5 L482.5,537.8 L484,531.9 L485.4,526.5 L486.9,521.7 L488.4,517.5 L489.9,513.3 L491.4,508.6 L492.9,502.6 L494.3,495.2 L495.8,486.6 L497.3,477.4 L498.8,468 L500.3,458.7 L501.7,450 L503.2,443.1 L504.7,438.7 L506.2,436.9 L507.7,436.7 L509.1,437.6 L510.6,439.9 L512.1,443.9 L513.6,449.5 L515.1,455.4 L516.5,460.5 L518,464.4 L519.5,467.8 L521,471.9 L522.5,476.8 L523.9,482 L525.4,486.7 L526.9,490.8 L528.4,495.1 L529.9,501 L531.3,509.2 L532.8,519.2 L534.3,529.8 L535.8,539.3 L537.3,546.7 L538.7,552 L540.2,555.4 L541.7,557.8 L543.2,559.9 L544.7,562.4 L546.1,565.3 L547.6,568.3 L549.1,571.1 L550.6,573.6 L552.1,576 L553.5,578.3 L555,580.7 L556.5,583.3 L558,586 L559.5,588.6 L560.9,590.7 L562.4,592.2 L563.9,593.4 L565.4,594.4 L566.9,595.2 L568.3,595.4 L569.8,594.9 L571.3,593.8 L572.8,592.8 L574.3,592.7 L575.7,594.1 L577.2,596.3 L578.7,598.6 L580.2,600.3 L581.7,601.1 L583.1,601.3 L584.6,601.5 L586.1,602 L587.6,602.9 L589.1,604 L590.6,605.3 L592,606.4 L593.5,607.3 L595,607.7 L596.5,607.5 L598,606.9 L599.4,606.1 L600.9,605.3 L602.4,605 L603.9,605.4 L605.4,606.3 L606.8,607.4 L608.3,608.5 L609.8,609.2 L611.3,609.6 L612.8,609.8 L614.2,609.8 L615.7,609.6 L617.2,609.2 L618.7,608.7 L620.2,608.2 L621.6,607.9 L623.1,607.9 L624.6,608.2 L626.1,608.7 L627.6,609.2 L629,609.6 L630.5,609.8 L632,609.9"/>
<text class="sm-d-label" x="456.4" y="625" font-size="11" text-anchor="middle">0.2</text>
<text class="sm-d-label" x="518.2" y="625" font-size="11" text-anchor="middle">0.3</text>
<text class="sm-d-label" x="580" y="625" font-size="11" text-anchor="middle">0.4</text>
</svg>
<figcaption>The 5,000 MCMC samples: each parameter’s distribution on the diagonal, each pair of parameters below, their correlations above.</figcaption>
</figure>

The distributions on the diagonal give the range and likelihood of each
parameter. $\beta$ is most likely near 0.50, with 95% of samples between 0.42
and 0.59. $\gamma$ is tightly constrained, between 0.069 and 0.073.

The strong negative correlation between $\beta$ and $\delta$ (−0.962) comes
from their neighbouring places in the SEIR flow and the tradeoff between them:
how fast the virus is transmitted against how long it takes a person to
become infectious. To fit the same curve, the higher the transmission rate,
the longer the virus can incubate; as the transmission rate drops, people
must become infectious faster.

## The final SEIR model

Working backward from the data to the equations’ parameters, then building a
posterior belief about how likely each set of values is, gives a final SEIR
model. The chart shows the share of people susceptible, exposed, infectious
and recovered over time in China, with 90% bands from 100 parameter sets
drawn from the MCMC samples. (The shares are of the model’s starting
population of 123,500, not of China.)

<figure class="sm-diagram sm-chart">
<!-- covid:final -->
<svg viewBox="0 0 660 336" role="img" aria-label="The fitted SEIR model for China: the share of the modelled population susceptible, exposed, infectious and recovered by day, each a line with its 90% band from 100 parameter sets drawn from the MCMC samples. Susceptible falls from 97% to near zero by day 40, recovered rises to about 94%, infectious peaks near 45% around day 26, and exposed, the widest band, peaks near 18% around day 19.">
<line class="sm-d-grid" x1="64" y1="290" x2="564" y2="290"/>
<text class="sm-d-label" x="57" y="294" font-size="12" text-anchor="end">0%</text>
<line class="sm-d-grid" x1="64" y1="222.5" x2="564" y2="222.5"/>
<text class="sm-d-label" x="57" y="226.5" font-size="12" text-anchor="end">25%</text>
<line class="sm-d-grid" x1="64" y1="155" x2="564" y2="155"/>
<text class="sm-d-label" x="57" y="159" font-size="12" text-anchor="end">50%</text>
<line class="sm-d-grid" x1="64" y1="87.5" x2="564" y2="87.5"/>
<text class="sm-d-label" x="57" y="91.5" font-size="12" text-anchor="end">75%</text>
<line class="sm-d-grid" x1="64" y1="20" x2="564" y2="20"/>
<text class="sm-d-label" x="57" y="24" font-size="12" text-anchor="end">100%</text>
<line class="sm-d-grid" x1="64" y1="20" x2="64" y2="290"/>
<text class="sm-d-label" x="64" y="307" font-size="12" text-anchor="middle">0</text>
<line class="sm-d-grid" x1="144.6" y1="20" x2="144.6" y2="290"/>
<text class="sm-d-label" x="144.6" y="307" font-size="12" text-anchor="middle">10</text>
<line class="sm-d-grid" x1="225.3" y1="20" x2="225.3" y2="290"/>
<text class="sm-d-label" x="225.3" y="307" font-size="12" text-anchor="middle">20</text>
<line class="sm-d-grid" x1="305.9" y1="20" x2="305.9" y2="290"/>
<text class="sm-d-label" x="305.9" y="307" font-size="12" text-anchor="middle">30</text>
<line class="sm-d-grid" x1="386.6" y1="20" x2="386.6" y2="290"/>
<text class="sm-d-label" x="386.6" y="307" font-size="12" text-anchor="middle">40</text>
<line class="sm-d-grid" x1="467.2" y1="20" x2="467.2" y2="290"/>
<text class="sm-d-label" x="467.2" y="307" font-size="12" text-anchor="middle">50</text>
<line class="sm-d-grid" x1="547.9" y1="20" x2="547.9" y2="290"/>
<text class="sm-d-label" x="547.9" y="307" font-size="12" text-anchor="middle">60</text>
<path class="sm-d-band sm-d-c3" d="M64,27.7 L72.1,28.6 L80.1,30.2 L88.2,32.5 L96.3,35.4 L104.3,39 L112.4,43.4 L120.5,48.7 L128.5,55 L136.6,62.4 L144.6,71.1 L152.7,81 L160.8,92.3 L168.8,104.6 L176.9,118 L185,132.4 L193,147.5 L201.1,162.9 L209.2,178.1 L217.2,192.6 L225.3,206.3 L233.4,219.2 L241.4,230.8 L249.5,241 L257.5,249.7 L265.6,257 L273.7,263.1 L281.7,267.9 L289.8,271.9 L297.9,275.1 L305.9,277.7 L314,279.8 L322.1,281.5 L330.1,282.8 L338.2,283.9 L346.3,284.8 L354.3,285.5 L362.4,286.1 L370.5,286.6 L378.5,287 L386.6,287.3 L394.6,287.6 L402.7,287.8 L410.8,288 L418.8,288.2 L426.9,288.4 L435,288.5 L443,288.6 L451.1,288.7 L459.2,288.8 L467.2,288.9 L475.3,288.9 L483.4,289 L491.4,289 L499.5,289.1 L507.5,289.1 L515.6,289.1 L523.7,289.2 L531.7,289.2 L539.8,289.2 L547.9,289.3 L555.9,289.3 L564,289.3 L564,289.8 L555.9,289.8 L547.9,289.8 L539.8,289.8 L531.7,289.8 L523.7,289.8 L515.6,289.8 L507.5,289.8 L499.5,289.8 L491.4,289.8 L483.4,289.7 L475.3,289.7 L467.2,289.7 L459.2,289.7 L451.1,289.7 L443,289.6 L435,289.6 L426.9,289.5 L418.8,289.5 L410.8,289.4 L402.7,289.4 L394.6,289.3 L386.6,289.2 L378.5,289 L370.5,288.8 L362.4,288.6 L354.3,288.4 L346.3,288 L338.2,287.6 L330.1,287.1 L322.1,286.4 L314,285.4 L305.9,284.2 L297.9,282.7 L289.8,280.6 L281.7,277.9 L273.7,274.5 L265.6,270 L257.5,264.3 L249.5,257.2 L241.4,248.5 L233.4,238.1 L225.3,225.8 L217.2,211.9 L209.2,196.5 L201.1,180 L193,162.8 L185,145.7 L176.9,129.2 L168.8,113.6 L160.8,99.3 L152.7,86.5 L144.6,75.3 L136.6,65.6 L128.5,57.3 L120.5,50.4 L112.4,44.6 L104.3,39.8 L96.3,35.9 L88.2,32.8 L80.1,30.4 L72.1,28.6 L64,27.7Z"/>
<path class="sm-d-series sm-d-c3" d="M64,27.7 L72.1,28.6 L80.1,30.3 L88.2,32.6 L96.3,35.6 L104.3,39.4 L112.4,44 L120.5,49.5 L128.5,56.1 L136.6,63.9 L144.6,73.1 L152.7,83.6 L160.8,95.6 L168.8,108.9 L176.9,123.4 L185,138.9 L193,155.1 L201.1,171.4 L209.2,187.3 L217.2,202.6 L225.3,216.7 L233.4,229.4 L241.4,240.4 L249.5,249.9 L257.5,257.8 L265.6,264.2 L273.7,269.4 L281.7,273.6 L289.8,276.9 L297.9,279.5 L305.9,281.5 L314,283.1 L322.1,284.4 L330.1,285.3 L338.2,286.1 L346.3,286.7 L354.3,287.2 L362.4,287.6 L370.5,288 L378.5,288.2 L386.6,288.4 L394.6,288.6 L402.7,288.8 L410.8,288.9 L418.8,289 L426.9,289.1 L435,289.2 L443,289.2 L451.1,289.3 L459.2,289.3 L467.2,289.4 L475.3,289.4 L483.4,289.5 L491.4,289.5 L499.5,289.5 L507.5,289.5 L515.6,289.6 L523.7,289.6 L531.7,289.6 L539.8,289.6 L547.9,289.6 L555.9,289.6 L564,289.6"/>
<path class="sm-d-band sm-d-c3" d="M64,290 L72.1,289.9 L80.1,289.6 L88.2,289.2 L96.3,288.7 L104.3,288.1 L112.4,287.3 L120.5,286.4 L128.5,285.3 L136.6,283.9 L144.6,282.3 L152.7,280.3 L160.8,277.9 L168.8,275.2 L176.9,271.9 L185,268.1 L193,263.7 L201.1,258.6 L209.2,252.9 L217.2,246.6 L225.3,239.6 L233.4,232.1 L241.4,224.4 L249.5,216.4 L257.5,208.1 L265.6,199.5 L273.7,190.8 L281.7,182.1 L289.8,173.5 L297.9,165.1 L305.9,156.8 L314,148.7 L322.1,141 L330.1,133.5 L338.2,126.5 L346.3,119.7 L354.3,113.4 L362.4,107.3 L370.5,101.7 L378.5,96.3 L386.6,91.3 L394.6,86.6 L402.7,82.2 L410.8,78 L418.8,74.1 L426.9,70.5 L435,67.1 L443,63.9 L451.1,61 L459.2,58.2 L467.2,55.6 L475.3,53.2 L483.4,50.9 L491.4,48.8 L499.5,46.8 L507.5,45 L515.6,43.3 L523.7,41.7 L531.7,40.3 L539.8,38.9 L547.9,37.6 L555.9,36.4 L564,35.3 L564,37.2 L555.9,38.4 L547.9,39.7 L539.8,41.1 L531.7,42.5 L523.7,44.1 L515.6,45.7 L507.5,47.6 L499.5,49.5 L491.4,51.5 L483.4,53.7 L475.3,56.1 L467.2,58.6 L459.2,61.2 L451.1,64.1 L443,67.2 L435,70.4 L426.9,74 L418.8,77.7 L410.8,81.7 L402.7,86 L394.6,90.6 L386.6,95.5 L378.5,100.7 L370.5,106.2 L362.4,112 L354.3,118.2 L346.3,124.7 L338.2,131.5 L330.1,138.6 L322.1,146.1 L314,153.8 L305.9,161.8 L297.9,170.1 L289.8,178.5 L281.7,187 L273.7,195.6 L265.6,204.2 L257.5,212.6 L249.5,220.9 L241.4,228.8 L233.4,236.4 L225.3,243.4 L217.2,249.9 L209.2,255.8 L201.1,261 L193,265.8 L185,270 L176.9,273.6 L168.8,276.6 L160.8,279.2 L152.7,281.4 L144.6,283.2 L136.6,284.7 L128.5,285.9 L120.5,286.9 L112.4,287.7 L104.3,288.4 L96.3,288.9 L88.2,289.3 L80.1,289.6 L72.1,289.9 L64,290Z"/>
<path class="sm-d-series sm-d-c3" d="M64,290 L72.1,289.9 L80.1,289.6 L88.2,289.3 L96.3,288.8 L104.3,288.3 L112.4,287.6 L120.5,286.7 L128.5,285.6 L136.6,284.4 L144.6,282.8 L152.7,280.9 L160.8,278.6 L168.8,275.9 L176.9,272.8 L185,269.1 L193,264.8 L201.1,259.9 L209.2,254.4 L217.2,248.3 L225.3,241.6 L233.4,234.4 L241.4,226.7 L249.5,218.7 L257.5,210.3 L265.6,201.8 L273.7,193.1 L281.7,184.5 L289.8,175.9 L297.9,167.4 L305.9,159.2 L314,151.2 L322.1,143.5 L330.1,136.1 L338.2,129 L346.3,122.3 L354.3,115.9 L362.4,109.8 L370.5,104.1 L378.5,98.6 L386.6,93.5 L394.6,88.8 L402.7,84.3 L410.8,80 L418.8,76.1 L426.9,72.4 L435,68.9 L443,65.6 L451.1,62.6 L459.2,59.8 L467.2,57.1 L475.3,54.6 L483.4,52.3 L491.4,50.2 L499.5,48.2 L507.5,46.3 L515.6,44.5 L523.7,42.9 L531.7,41.3 L539.8,39.9 L547.9,38.6 L555.9,37.3 L564,36.2"/>
<path class="sm-d-band sm-d-c2" d="M64,288.9 L72.1,286.9 L80.1,285.3 L88.2,283.8 L96.3,282.1 L104.3,280.2 L112.4,278 L120.5,275.3 L128.5,272.2 L136.6,268.6 L144.6,264.4 L152.7,259.4 L160.8,253.5 L168.8,246.8 L176.9,239.6 L185,231.6 L193,223 L201.1,214.1 L209.2,205.6 L217.2,197.1 L225.3,189.1 L233.4,182.3 L241.4,176.3 L249.5,171.8 L257.5,168.7 L265.6,166.9 L273.7,166.4 L281.7,166.9 L289.8,168.4 L297.9,170.7 L305.9,173.7 L314,177.4 L322.1,181.6 L330.1,185.9 L338.2,190.5 L346.3,195.2 L354.3,200 L362.4,204.8 L370.5,209.5 L378.5,214 L386.6,218.4 L394.6,222.7 L402.7,226.7 L410.8,230.6 L418.8,234.3 L426.9,237.7 L435,241 L443,244.1 L451.1,247.1 L459.2,249.8 L467.2,252.4 L475.3,254.9 L483.4,257.1 L491.4,259.3 L499.5,261.3 L507.5,263.2 L515.6,264.9 L523.7,266.6 L531.7,268.1 L539.8,269.6 L547.9,270.9 L555.9,272.2 L564,273.4 L564,275 L555.9,273.9 L547.9,272.7 L539.8,271.5 L531.7,270.1 L523.7,268.7 L515.6,267.1 L507.5,265.4 L499.5,263.6 L491.4,261.7 L483.4,259.7 L475.3,257.5 L467.2,255.2 L459.2,252.7 L451.1,250 L443,247.2 L435,244.2 L426.9,241 L418.8,237.6 L410.8,234 L402.7,230.2 L394.6,226.2 L386.6,222.1 L378.5,217.7 L370.5,213.2 L362.4,208.5 L354.3,203.7 L346.3,198.9 L338.2,194 L330.1,189.3 L322.1,184.8 L314,180.5 L305.9,176.7 L297.9,173.5 L289.8,171.1 L281.7,169.7 L273.7,169.3 L265.6,170.2 L257.5,172.4 L249.5,176.1 L241.4,180.9 L233.4,187.1 L225.3,194.2 L217.2,202.1 L209.2,210.4 L201.1,219 L193,227.5 L185,235.7 L176.9,243.3 L168.8,250.3 L160.8,256.6 L152.7,262 L144.6,266.8 L136.6,270.9 L128.5,274.4 L120.5,277.3 L112.4,279.8 L104.3,281.8 L96.3,283.5 L88.2,284.9 L80.1,286.2 L72.1,287.5 L64,288.9Z"/>
<path class="sm-d-series sm-d-c2" d="M64,288.9 L72.1,287.3 L80.1,285.9 L88.2,284.4 L96.3,282.9 L104.3,281.1 L112.4,279 L120.5,276.5 L128.5,273.5 L136.6,270 L144.6,265.8 L152.7,260.8 L160.8,255.2 L168.8,248.7 L176.9,241.6 L185,233.8 L193,225.4 L201.1,216.8 L209.2,208.1 L217.2,199.6 L225.3,191.7 L233.4,184.7 L241.4,178.7 L249.5,174 L257.5,170.6 L265.6,168.5 L273.7,167.8 L281.7,168.2 L289.8,169.8 L297.9,172.2 L305.9,175.3 L314,179.1 L322.1,183.3 L330.1,187.7 L338.2,192.4 L346.3,197.2 L354.3,202 L362.4,206.7 L370.5,211.4 L378.5,215.9 L386.6,220.3 L394.6,224.5 L402.7,228.5 L410.8,232.3 L418.8,235.9 L426.9,239.4 L435,242.6 L443,245.7 L451.1,248.6 L459.2,251.3 L467.2,253.8 L475.3,256.2 L483.4,258.4 L491.4,260.5 L499.5,262.5 L507.5,264.3 L515.6,266.1 L523.7,267.7 L531.7,269.2 L539.8,270.6 L547.9,271.9 L555.9,273.1 L564,274.2"/>
<path class="sm-d-band sm-d-c1" d="M64,283.4 L72.1,284 L80.1,283.8 L88.2,283 L96.3,281.8 L104.3,280.2 L112.4,278.1 L120.5,275.6 L128.5,272.6 L136.6,269.1 L144.6,265.1 L152.7,260.6 L160.8,255.8 L168.8,250.8 L176.9,245.7 L185,241 L193,236.8 L201.1,233.5 L209.2,231.5 L217.2,230.8 L225.3,231.5 L233.4,233.2 L241.4,236.1 L249.5,240.1 L257.5,244.7 L265.6,249.4 L273.7,254.2 L281.7,259.1 L289.8,263.6 L297.9,267.6 L305.9,271.2 L314,274.3 L322.1,276.9 L330.1,279.2 L338.2,281.1 L346.3,282.6 L354.3,284 L362.4,285.1 L370.5,286 L378.5,286.7 L386.6,287.3 L394.6,287.8 L402.7,288.2 L410.8,288.5 L418.8,288.8 L426.9,289 L435,289.2 L443,289.3 L451.1,289.4 L459.2,289.5 L467.2,289.6 L475.3,289.7 L483.4,289.7 L491.4,289.8 L499.5,289.8 L507.5,289.8 L515.6,289.9 L523.7,289.9 L531.7,289.9 L539.8,289.9 L547.9,289.9 L555.9,289.9 L564,289.9 L564,290 L555.9,289.9 L547.9,289.9 L539.8,289.9 L531.7,289.9 L523.7,289.9 L515.6,289.9 L507.5,289.9 L499.5,289.8 L491.4,289.8 L483.4,289.8 L475.3,289.8 L467.2,289.7 L459.2,289.7 L451.1,289.6 L443,289.5 L435,289.4 L426.9,289.3 L418.8,289.2 L410.8,289 L402.7,288.8 L394.6,288.5 L386.6,288.2 L378.5,287.8 L370.5,287.3 L362.4,286.7 L354.3,286 L346.3,285.2 L338.2,284.2 L330.1,283 L322.1,281.5 L314,279.8 L305.9,277.7 L297.9,275.3 L289.8,272.6 L281.7,269.7 L273.7,266.5 L265.6,263.2 L257.5,260 L249.5,256.9 L241.4,254.3 L233.4,252.2 L225.3,250.9 L217.2,250.4 L209.2,250.9 L201.1,252.1 L193,254.2 L185,256.8 L176.9,259.8 L168.8,263 L160.8,266.2 L152.7,269.3 L144.6,272.3 L136.6,274.9 L128.5,277.3 L120.5,279.3 L112.4,281.1 L104.3,282.5 L96.3,283.7 L88.2,284.5 L80.1,284.9 L72.1,284.7 L64,283.4Z"/>
<path class="sm-d-series sm-d-c1" d="M64,283.4 L72.1,284.3 L80.1,284.3 L88.2,283.7 L96.3,282.6 L104.3,281.2 L112.4,279.4 L120.5,277.3 L128.5,274.7 L136.6,271.8 L144.6,268.4 L152.7,264.7 L160.8,260.6 L168.8,256.4 L176.9,252.2 L185,248.2 L193,244.7 L201.1,242 L209.2,240.2 L217.2,239.5 L225.3,240 L233.4,241.6 L241.4,244.2 L249.5,247.5 L257.5,251.4 L265.6,255.5 L273.7,259.7 L281.7,263.7 L289.8,267.5 L297.9,270.9 L305.9,273.9 L314,276.6 L322.1,278.9 L330.1,280.8 L338.2,282.5 L346.3,283.8 L354.3,284.9 L362.4,285.9 L370.5,286.6 L378.5,287.2 L386.6,287.7 L394.6,288.2 L402.7,288.5 L410.8,288.8 L418.8,289 L426.9,289.2 L435,289.3 L443,289.4 L451.1,289.5 L459.2,289.6 L467.2,289.7 L475.3,289.7 L483.4,289.8 L491.4,289.8 L499.5,289.8 L507.5,289.9 L515.6,289.9 L523.7,289.9 L531.7,289.9 L539.8,289.9 L547.9,289.9 L555.9,289.9 L564,289.9"/>
<text class="sm-d-key sm-d-c3" x="191" y="112.9" font-size="13" text-anchor="start">Susceptible</text>
<text class="sm-d-key sm-d-c3" x="572" y="40.2" font-size="13" text-anchor="start">Recovered</text>
<text class="sm-d-key sm-d-c2" x="572" y="278.2" font-size="13" text-anchor="start">Infectious</text>
<text class="sm-d-key sm-d-c1" x="261.5" y="237.7" font-size="13" text-anchor="start">Exposed</text>
<text class="sm-d-label" x="314" y="328" font-size="12" text-anchor="middle">Days since 22 January 2020</text>
<text class="sm-d-label" x="18" y="155" font-size="12" text-anchor="middle" transform="rotate(-90 18 155)">Share of the population</text>
</svg>
<figcaption>Exposed is the least certain of the four.</figcaption>
</figure>

Most of the uncertainty is in the exposed share. My intuition is that the
susceptible, infectious and recovered curves are pinned down by the shape of
the infection curve we fit. The exposed share leaves more room for tradeoffs
between contact rate, chance of transmission and incubation rate. The delay
between exposure and becoming infectious allows many exposure scenarios that
would still describe the data.
