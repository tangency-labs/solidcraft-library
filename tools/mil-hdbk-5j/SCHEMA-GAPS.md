# What material cards still can't hold

Found while writing 1,111 cards from every room-temperature design table of MIL-HDBK-5J. The counts are
cards. Until a gap is closed, the card says in its description what was left off.

Card schemas 3 and 4 (tangency-labs/solidcraft#27578 and #36342) closed the larger gaps, such as diameter,
cross-section area, casting class, temperature range, reduction of area and one value for each thickness.

## Proposed in tangency-labs/solidcraft#39547

1. **Temper, heat treatment and cladding as fields (all cards).** They are only in the name and the
   description, so a library can't filter by them.
2. **Stress-corrosion rating (70 cards).** Rated A to D by grain direction (Table 3.1.2.3.1(a)).
3. **A library material needs a density (10 columns).** The handbook prints none for 7249 hand forgings, so
   they have no cards.

## Not proposed yet

4. **Edgewise bearing in thick plate (106 cards).** Table 3.1.2.1.1 takes 5 to 15 % off for a load on the plate's
   edge. A tool that reads the card's number would miss it.
5. **Small ones:** the width of the stock (9), shear yield strength (8), total strain at failure (8), shear
   strength by plane and loading direction (4), electrical conductivity (2).

## Not started

- Curves: strength against temperature, stress-strain, tangent modulus, creep and fatigue.
- Fracture toughness, which also needs a crack plane and direction.
