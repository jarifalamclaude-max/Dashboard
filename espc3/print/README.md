# Ghore / lab e PCB banano (toner transfer + ferric chloride)

## Ki ki lagbe
- Single-sided copper clad board, kompokkhe 4 x 6 inch (board 78.4 x 147 mm). FR-4 hole bhalo.
- Laser printer (inkjet hobe na) ar glossy paper (magazine page / photo glossy / sticker er backing paper)
- Kapor istri (steam off), sandpaper 600-1000 ba steel wool, dishwash
- Ferric chloride powder, plastic tray (metal na), gloves, chosma
- Acetone ba nail polish remover, permanent marker (fine)
- Mini drill + bit: 0.8 mm (R, C), 1.0 mm (header, XT30 peg), 1.9-2.0 mm (XT30 power pin), 3.2 mm (M3 hole)
- Multimeter (continuity check)

## File
1. `1_bottom_copper_PRINT_THIS_no_mirror.pdf`: eita toner transfer er jonno. Mirror koro na.
2. `2_top_component_placement_guide.pdf`: kon part kothay boshbe, solder korar shomoy dekhe nio.
3. `3_top_silkscreen_transfer_optional_mirrored.pdf`: chaile top side e label transfer korte paro (optional).

## Dhap
1. Print: Actual size / 100%, "fit to page" OFF. 50 mm dag ta mepe dekho. Toner darkness max.
2. Board kato, sand kore chokchoke koro, dishwash diye dhuye shukao. Haat diye copper chhuyo na.
3. Paper ulta kore (toner copper er dike) boshao, tape diye atkao. Istri full gorom, 5-8 minute chap diye ghurao, kinara gulay beshi.
4. Thanda hole pani te 10-15 minute bhijao, aste aste paper ghoshe tulo.
5. Check: "DUBURI C3" lekha copper side theke thik bhabe pora jabe. Ulta dekhale bhul hoyeche, abar koro.
   Kono trace bhanga thakle marker diye bhorao. Header pin er majher trace (0.2 mm gap) bhalo kore dekho.
6. Etch: gorom pani te ferric chloride gulao, board dubao, tray naraite thako. 15-30 minute.
7. Pani diye dhuye acetone diye toner tulo.
8. Multimeter diye check: GND, 3V3, SCK, MOSI pashapashi pin gulay short ache kina. Short thakle blade diye kete dao.
9. Drill koro (pad er majher choto dag ta center hisebe kaj korbe). Upor theke chhoto bit diye shuru koro.
10. Part top side e boshiye bottom e solder koro. Pad lift hoy, tai beshi shomoy iron dhoro na.

## Shabdhanota
- Ferric chloride kapor, metal ar tile e dag fele. Gloves porbe, khola jaygay kaj korbe.
- Babohar kora ferric chloride drain e felo na; baking soda mishiye shuke felo ba lab er niyom manbe.
