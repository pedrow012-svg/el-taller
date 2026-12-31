titulo: The archive of the common exists. And the model tells an eczema apart far worse than a tumor
titulo_seo: The common exists: the model tells it apart worse
fecha: 2026-11-17
resumen: 3,061 cases with a dermatologist's diagnosis, of common diseases. Measured with the same engine as our viewer: 42% accuracy at first match, against 77% in tumor lesions.

We have a viewer that, when you feed it a photo of a skin lesion, shows you the most
similar cases from an archive and **does not diagnose anything**: it compares image
similarity and leaves the judgment to whoever is looking. It works because behind it there is an
archive with biopsies: **2,106 photos of six types of lesion** (melanoma, basal cell
carcinoma, actinic keratosis, nevus, seborrheic keratosis and squamous cell
carcinoma), licence `CC BY 4.0`.

The hole was obvious to anyone who actually uses it: **there are six things, and all of them are
tumor, pre-cancer or nevus.** There isn't a single eczema. No fungus. No rosacea. If a
GP feeds it a dermatitis, the viewer hands back a cancer name with a
low number next to it. And the caution notice we put on it doesn't fix the hole: it points at it.

So the question was whether an archive of **the common** exists —and with a licence that allows
using it—, and, above all, **whether the technique holds up when diseases look alike.**

## The archive: SCIN

**Skin Condition Image Network**, from Google Research (2024). Phone photos donated by
users in the United States with informed consent, and a dermatologist's label for each
case. This is the count, done by us over their own label table:

| | |
|---|---|
| cases in total | **5,033** |
| **with a dermatologist's diagnosis** | **3,061** |
| without diagnosis (empty field) | 1,972 |
| distinct diagnoses | **370** |

And of the common diseases, how many cases mention them (and how many have them as the
main diagnosis):

| disease | cases | main |
|---|---|---|
| eczema / atopic skin | 1,056 | 488 |
| allergic contact dermatitis | 873 | 270 |
| bites | 403 | 185 |
| urticaria | 332 | 214 |
| psoriasis | 308 | 109 |
| folliculitis | 268 | 142 |
| irritant dermatitis | 249 | 39 |
| **fungal (ringworm)** | 206 | 93 |
| drug rash | 148 | 58 |
| herpes zoster | 142 | 68 |
| impetigo | 121 | 69 |
| **acne** | 98 | 61 |
| pityriasis rosea | 80 | 44 |
| scabies | 63 | 21 |
| molluscum contagiosum | 63 | 18 |
| tinea versicolor | 53 | 37 |
| **rosacea** | 52 | 29 |

**The licence, said plainly:** it does not forbid commercial use, it allows producing and
sharing transformed material —and a vector is exactly that—, it requires saying where it
comes from and it forbids re-identifying people. **It is not `CC BY`**: it is a three-page
licence of their own, and before selling anything with it you have to read it in full and
with a lawyer. Here we say so and we do not over-interpret.

## How it was measured

With **the same engine the viewer uses** (a skin encoder from `HAI-DEF`, `448×448`, on
CPU, no graphics card) and the same idea: the vector of each photo, cosine between all of
them, and look at who comes first.

**9 common diseases** were chosen and, from each one, **49 or 50 cases with a clear main
label** (weight ≥ 0.5 in the dermatologists' combined label, so as not to measure ambiguous
cases). Total: **424 photos**, one per case.

```sh
python3 medidas/mide_acierto_scin.py <carpeta_de_fotos> lista.tsv
```

`lista.tsv` carries three columns: `case_id`, diagnosis and image path. The measurer
trains nothing, writes nothing into the product's archive and leaves the vectors in cache so
it can be repeated without recalculating them.

## The numbers

| what is measured | result |
|---|---|
| **the 1st match is of the same disease** | **179 / 424 = 42.2%** |
| **any of the 5 is** | **334 / 424 = 78.8%** |
| chance (always saying the most common one) | 11.4% |

And per disease, which is where the information is:

| disease | accuracy at 1st |
|---|---|
| **rosacea** | **72%** |
| urticaria | 64% |
| acne | 52% |
| fungal (ringworm) | 51% |
| psoriasis | 40% |
| eczema | 34% |
| folliculitis | 30% |
| bites | 28% |
| **allergic contact dermatitis** | **24%** |

**The contrast with what we already had is the news:** in the tumor lesions of the archive
with biopsies, the first match is of the same disease **76.8%** of the time and one of the
five **97.4%** (measured over the 2,106 photos, chance 36.8%).

**⇒ The technique transfers, but with half the aim.** And the order of the table is not a
whim: the more the diseases look alike at a glance, the worse image similarity discriminates.

## The uncomfortable part, said before anyone asks

**The one it tells apart worst is allergic contact dermatitis: 24%.** It is the most common
class in the archive (873 cases) and it is, at the same time, the everyday bread of an occupational-health
doctor.

There are two reasons, and neither is an excuse:

1. **In SCIN there is no biopsy.** The label is "what a dermatologist says looking at the
   photo", not a lab result. That makes the floor softer than in the tumor archive.
2. **Eczema, irritant dermatitis and allergic dermatitis look alike on purpose**:
   they are the same family of inflammation with a different cause. An image comparator
   doesn't see the cause; it sees the skin.

A specialist from the mutual insurer said it with more wit and more reason: **the
lesions she sees in her work are easy to diagnose because they are caused by an identified
agent.** That is: **the very class that our engine measures worst is the one that needs a
comparator least.** The bad figure and the real need point to the same place.

## What this means

- **The archive of the common exists and can be used.** That is no longer a hypothesis.
- **The honest number is a different one depending on what you are talking about.** Saying
  "similar lesions with a biopsy" (76.8%) is not the same as "similar common diseases" (42.2%).
  Mixing them in one sentence would be lying with two truths.
- **And the product would have to speak differently depending on the group**, with its notice
  in front. A low number next to an eczema is not a worse diagnosis: it is an archive that is
  not made for that yet.

## The complete measurement: 3,060 cases and 211 diseases in play

The pilot left a question open: **how far does accuracy drop when the archive does not have nine
diseases, but all the ones it has?** It is measured now, and it is the figure that matters for a
real tool: **3,060 photos, one per diagnosed case, 211 distinct diseases.**

| what is measured | pilot (9 diseases) | **complete (211 diseases)** |
|---|---|---|
| **the 1st match is of the same disease** | 42.2% | **19.8%** |
| **any of the 5 is** | 78.8% | **47.8%** |
| chance (always saying the most common one) | 11.4% | 5.1% |

**The drop is not a failure of the measurement: it is the question.** With nine diseases to
choose from, getting it right is easier. With **211** —almost all alike in pairs, and many with
fewer than five cases— first place becomes much harder. **The honest number for a real
tool is the second one: one in five.**

Frequent diseases, with their accuracy at first match in the complete corpus:

| disease | cases | accuracy at 1st |
|---|---|---|
| **rosacea** | 29 | **44.8%** |
| urticaria | 214 | 38.3% |
| acne | 61 | 36.1% |
| tinea versicolor | 37 | 35.1% |
| eczema | 488 | 29.1% |
| herpes simplex | 55 | 29.1% |
| drug rash | 58 | 25.9% |
| fungal (ringworm) | 92 | 25.0% |
| psoriasis | 109 | 22.0% |
| herpes zoster | 68 | 22.1% |
| allergic contact dermatitis | 270 | 21.1% |
| pityriasis rosea | 44 | 20.5% |
| folliculitis | 142 | 18.3% |
| impetigo | 69 | 17.4% |
| bites | 185 | 16.8% |

**And here is the figure that closes a discussion in this house, outright: the contact
dermatitis family is, for this comparator, practically invisible.**

| | cases | accuracy at 1st |
|---|---|---|
| irritant dermatitis | 39 | **0%** |
| contact dermatitis (unspecified) | 36 | **2.8%** |
| "acute dermatitis, NOS" | 46 | **2.2%** |

**Zero out of thirty-nine.** It is not that it gets it right rarely: it is that **image
similarity cannot tell an irritant dermatitis from everything else.** And it is not a
misfortune, it is a lesson: **an occupational-health doctor said the lesions she sees in her work are easy to diagnose
because an identified agent causes them.** That is, **the class this engine cannot see is
precisely the one a professional resolves with the patient's history and not with a photo.**

**⇒ The comparator does not replace that eye: it works for the diseases where the image
carries the information —urticaria, rosacea, acne, fungal—, and not for those resolved
by asking.** Knowing which is which is exactly what makes the tool useful.

## The boundaries of this measurement

1. **424 photos, 9 diseases, a single photo per case.** It is a pilot, not a census.
2. **One engine and one configuration.** Sharpening it or changing encoder has not been tried.
3. **Phone photos donated in the United States**, with the phototypes they have there. Outside
   there it is worth less, the same as in the tumor archive.
4. **The label is from a dermatologist looking at the photo**, not a biopsy.
5. **The complete measurement was done the same day** and is above: **3,060 photos, 211 diseases,
   19.8% at first match.** What is still missing is **an archive with biopsies for the common**
   —in SCIN the label is from a dermatologist looking at the photo— and **trying another
   encoder**, because all of this is measured with only one.

## The files

- Measurer: `medidas/mide_acierto_scin.py` (measurement script; it is not published, but the method is described above)
- Measured sample and cached vectors: `scin_piloto/` (425 photos, 511 MB)
- **Complete corpus measured: `scin_completo/` (3,061 photos, one per case, 3.7 GB)**; the output, in
  `medida_completa.txt`
- Labels and cases: `scin_labels.csv`, `scin_cases.csv` (downloaded from SCIN's public bucket)
- Command: `python3 medidas/mide_acierto_scin.py scin_piloto lista.tsv`
- Date of the measurement: **17 November 2026**
