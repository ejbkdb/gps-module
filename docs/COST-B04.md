Parts per board: $28.28  (SAM-M10Q $19.04 + E73 $7.58 = 94%)
Standard PCBA fixed fees per order: $134.02
   Setup, two sides                               $  51.12
   Stencil, two sides                             $  16.42
   Fixtures (2 for 1-29 pcs)                      $  16.42
   Handling fee (minimum)                         $  14.93
   Feeder loading, $1.53 x unique parts           $  30.60
   Hand soldering, per order (USB-C shell legs)   $   3.58
   Confirm placement                              $   0.45
   Packing                                        $   0.50

1 panel(s) assembled = 4 boards  (assembly/X-ray $9.78, parts $115.38; shipping not included)
   PCB single-PCB tier, lead-free HASL      $ 13.30   total $ 272.48   $ 68.12/board
   PCB single-PCB tier, ENIG                $ 25.70   total $ 284.88   $ 71.22/board
   PCB billed as panel, ENIG (+$25 eng.)    $ 49.40   total $ 308.58   $ 77.15/board

2 panel(s) assembled = 8 boards  (assembly/X-ray $19.56, parts $230.77; shipping not included)
   PCB single-PCB tier, lead-free HASL      $ 13.30   total $ 397.64   $ 49.71/board
   PCB single-PCB tier, ENIG                $ 25.70   total $ 410.04   $ 51.26/board
   PCB billed as panel, ENIG (+$25 eng.)    $ 49.40   total $ 433.74   $ 54.22/board

5 panel(s) assembled = 20 boards  (assembly/X-ray $40.70, parts $576.92; shipping not included)
   PCB single-PCB tier, lead-free HASL      $ 13.30   total $ 764.93   $ 38.25/board
   PCB single-PCB tier, ENIG                $ 25.70   total $ 777.33   $ 38.87/board
   PCB billed as panel, ENIG (+$25 eng.)    $ 49.40   total $ 801.03   $ 40.05/board
```

## Reading it
- **Parts are about 94 % SAM-M10Q + E73.** Those two cost $26.62 per board, and every other part together is under $2.
- **Fixed assembly fees are about $134 per order** whatever the quantity: two-sided setup, stencil, fixtures, handling, and $1.53 feeder loading for each of 20 unique parts. That is why 4 boards cost about $70 each and 20 boards about $39 each.
- **PCB price range.** The panel fits JLC's ≤ 102 mm single-PCB tier ($13.30 HASL / $25.70 ENIG for 5). If JLC re-classifies it as a customer panel it adds a $25 engineering fee (about $49 with ENIG). Prefer ENIG for the LGA GPS and the castellated E73.
- **Not included:** shipping, which is typically $15–30 for DHL or FedEx economy, and import duty or VAT.

## Cheaper option: one-sided Economic assembly
Economic assembly (setup $8.18, stencil $1.53, $3.07 per Extended part) brings the fixed fees down to about $35, saving about $100 per order. To use it:
1. Move every bottom-side part except USB-C and J1 to the top. The board grows about 4 mm.
2. Hand-solder the USB-C and J1 yourself.

Economic allows 2–30 boards for 4-layer 1.0 mm. The change is a layout edit in `hardware/gen/design.py`.
