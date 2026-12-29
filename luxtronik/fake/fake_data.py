
"""Default raw register data and access helpers for fake heat pumps."""

from luxtronik.cfi import (
    CALCULATIONS_DEFINITIONS,
    PARAMETERS_DEFINITIONS,
    VISIBILITIES_DEFINITIONS,
)
from luxtronik.cfi.constants import LUXTRONIK_CFI_REGISTER_BIT_SIZE
from luxtronik.shi import (
    INPUTS_DEFINITIONS,
    HOLDINGS_DEFINITIONS,
)
from luxtronik.shi.constants import LUXTRONIK_SHI_REGISTER_BIT_SIZE
from luxtronik.collections import extract_raw_value, get_raw_arr


class LuxtronikFakeBaseRawData:
    """Base class for fake raw register vectors."""

    DEFAULT_DATA = ()

    def __init__(self):
        """Initialize the attributes populated by a concrete data vector."""
        self.definitions = None
        self.register_bit_size = None
        self.data = list(self.DEFAULT_DATA)

    def set_raw(self, def_name_or_idx, values):
        """
        Store raw register values by the index of a matching definition
        or the provided starting index. The vector is extended with unavailable
        values on non-written indices when the requested range exceeds
        its current size.

        Args:
            def_name_or_idx (str | int): Definition name or register index.
            values (int | list | tuple): One value or a sequence of values.

        Raises:
            ValueError: If no suitable index was found for the data to be set.
        """
        definition = self.definitions[def_name_or_idx]
        if definition is None and not isinstance(def_name_or_idx, int):
            raise ValueError(f"Can not resolve definition or index for {def_name_or_idx}.")
        if definition is not None:
            index = definition.index
        else:
            index = def_name_or_idx
        if not isinstance(values, (list, tuple)):
            values = [values]
        count = len(values)

        if index + count > len(self.data):
            self.data.extend([None] * (index + count - len(self.data)))
        self.data[index : index + count] = values

    def get_raw(self, def_name_or_idx, count=None):
        """
        Return raw register values by the index of a matching definition
        or the provided starting index.

        Args:
            def_name_or_idx (str | int): Definition name or register index.
            count (int | None): Number of values to return. Defaults to the
                definition count, or one value for a raw register index.

        Returns:
            list: Register values padded with None when unavailable.

        Raises:
            ValueError: If no suitable index was found for the data to be retrieved.
        """
        definition = self.definitions[def_name_or_idx]
        if definition is None and not isinstance(def_name_or_idx, int):
            raise ValueError(f"Can not resolve definition or index for {def_name_or_idx}.")
        if definition is not None:
            index = definition.index
        else:
            index = def_name_or_idx
        if count is None and definition is not None:
            count = definition.count
        elif count is None:
            count = 1

        raw = self.data[index : index + count]
        raw.extend([None] * (count - len(raw)))
        return raw

    def set_user(self, def_name_or_idx, user_value):
        """
        Convert and store a user-facing value in the raw register vector.

        Args:
            def_name_or_idx (str | int): Definition name or definition index.
            user_value: Value in the field's user-facing representation.

        Raises:
            ValueError: If no suitable index was found for the data to be set,
                or the value could not be converted into its raw data format.
        """
        definition = self.definitions[def_name_or_idx]
        if definition is None:
            raise ValueError(f"Can not resolve definition for {def_name_or_idx}.")
        raw = definition.field_type.to_heatpump(user_value)
        if raw is None:
            raise ValueError(f"Cannot convert the value '{user_value}' to its raw data format.")
        values = get_raw_arr(
            definition,
            definition.field_type,
            raw,
            self.register_bit_size,
        )
        if values is None:
            raise ValueError(f"Cannot extract the raw value array from the fields raw data '{raw}'.")
        self.set_raw(definition.index, values)

    def get_user(self, def_name_or_idx):
        """
        Convert a definition's raw register values to its user-facing value.

        Args:
            def_name_or_idx (str | int): Definition name or definition index.

        Returns:
            The converted field value, or None if the definition is unknown.

        Raises:
            ValueError: If no suitable index was found for the data to be retrieved.
        """
        definition = self.definitions[def_name_or_idx]
        if definition is None:
            raise ValueError(f"Can not resolve definition for {def_name_or_idx}.")
        # This should never fail
        values = self.get_raw(definition.index, definition.count)
        # None is a valid response
        raw = extract_raw_value(
            definition,
            definition.field_type,
            values,
            self.register_bit_size,
            0
        )
        # None is still a valid response
        user_value = definition.field_type.from_heatpump(raw)
        return user_value

    def reset(self):
        """Restore the default fake data."""
        self.data.clear()
        self.data[:] = list(self.DEFAULT_DATA)


class LuxtronikFakeCalcRawData(LuxtronikFakeBaseRawData):
    """Fake raw data vector for CFI calculations."""

    DEFAULT_DATA = (
            1119879232,  1119879232,          0,           0,           4,  # 000-004
                    4,  1167609600, 1167609600,           0,           0,  # 005-009
                  241,         241,        150,         258,         198,  # 010-014
                    17,          22,        750,         500,         189,  # 015-019
                  182,         750,          0,           0,         260,  # 020-024
                  345,          50,       1500,          50,           1,  # 025-029
                    0,           1,          0,           1,           1,  # 030-034
                    0,           1,          0,           0,           1,  # 035-039
                    0,           0,          0,           0,           0,  # 040-044
                    0,           0,          0,           0,           0,  # 045-049
                    0,           1,          0,           0,           0,  # 050-054
                    0,    20016475,      11284,           0,           0,  # 055-059
                    0,      804664,          0,    20016475,    20015516,  # 060-064
                  956,           0,          0,           0,           0,  # 065-069
                    0,           0,          0,      863737,           0,  # 070-074
                354461,           0,          0,          61,           1,  # 075-079
                    5,          86,         51,          46,          57,  # 080-084
                    50,          46,         50,           0,           0,  # 085-089
                    0,           1,       -256,         255,            0,  # 090-094
            1757541391,  1703096080, 1683054365,  1682155117,  1680792448,  # 095-099
                  816,         810,        755,         755,         755,  # 100-104
                    5,           9,          9,           9,           9,  # 105-109
                    9,  1795612312, 1795707693,  1796021784,  1796365583,  # 110-114
            1796582815,           1,          0,           0,           0,  # 115-119
                    0,           0,          0,      215162,           3,  # 120-124
                    0,           0,          0,           0,           0,  # 125-129
                    0,           0,          0,           0,  1797446547,  # 130-134
                    0,         345,        261,           0,           0,  # 135-139
                    1,           0,          0,           0,           3,  # 140-144
                    0,           0,          1,           0,           0,  # 145-149
                    0,      792614,         41,        1454,           0,  # 150-154
                    0,        1000,          0,           0,           0,  # 155-159
                    0,           0,          0,           0,           0,  # 160-164
                    0,           0,          0,           1,           0,  # 165-169
                    0,           0,          0,           0,           1,  # 170-174
                    0,         194,          0,           9,          73,  # 175-179
                  1280,        1288,          0,           0,           0,  # 180-184
                    0,           0,          0,           0,           0,  # 185-189
                    0,           0,          0,           0,           0,  # 190-194
                    0,           0,          0,           0,           0,  # 195-199
                    0,           0,          0,           0,           0,  # 200-204
                    0,           0,          0,           0,           0,  # 205-209
                    0,           0,          0,           0,           0,  # 210-214
                    0,           0,          0,           0,           0,  # 215-219
                    0,           0,          0,           0,           0,  # 220-224
                    0,           0,          0,           0,           0,  # 225-229
                    0,           0,        185,         183,           0,  # 230-234
                    0,           0,          0,           0,           0,  # 235-239
                    0,           0,          0,           0,         640,  # 240-244
                    0,           0,          0,           0,           0,  # 245-249
                    0,           0,       1200,           0,           0,  # 250-254
                    0,           0,          0,           0,           0,  # 255-259
                    0,           0,          0,           0,           0,  # 260-264
                    0,           0, 2147483647,           0,           0,  # 265-269
                    0,           0, 2147483647,           0,           0,  # 270-274
    )

    def __init__(self):
        """Initialize calculation definitions and their default register values."""
        self.definitions = CALCULATIONS_DEFINITIONS
        self.register_bit_size = LUXTRONIK_CFI_REGISTER_BIT_SIZE
        self.data = list(self.DEFAULT_DATA)


class LuxtronikFakeParaRawData(LuxtronikFakeBaseRawData):
    """Fake raw data vector for CFI parameters."""

    DEFAULT_DATA = (
                      0,           0,         750,           0,          4,  # 000-004
                      4,  1167609600,  1167609600,           0,          0,  # 005-009
                  -200,         270,         210,           0,        340,  # 010-014
                    200,           0,         350,         350,          0,  # 015-019
                      0,           0,           0,           0,          0,  # 020-024
                      0,           0,           0,           4,          0,  # 025-029
                      0,           0,           0,           0,          0,  # 030-034
                      0,           1,           1,           0,          0,  # 035-039
                      0,           1,           0,           0,         70,  # 040-044
                    15,           3,         650,           0,          0,  # 045-049
                      0,       10800,           0,           0,        500,  # 050-054
                    500,         500,         500,         330,        330,  # 055-059
                    200,         200,         200,         200,         24,  # 060-064
                    24,           0,          72,          72,         72,  # 065-069
                    24,          24,          24,          24,         20,  # 070-074
                      0,           0,           0,           4,          0,  # 075-079
                      0,      215162,           0,           0,        700,  # 080-084
                      0,           1,         560,          35,         70,  # 085-089
                  -160,         350,        -200,         -90,       1200,  # 090-094
                    50,         500,           0,          60,          0,  # 095-099
                      0,           0,           0,           0,          0,  # 100-104
                    500,           0,           0,           0,          0,  # 105-109
                    150,        -200,           0,          61,          0,  # 110-114
                1209600,           2,           1,           3,          4,  # 115-119
                      0,           0,          40,          20,        700,  # 120-124
                    20,          50,           0,           0,          0,  # 125-129
                      1,           0,         190,         190,         50,  # 130-134
                    50,  1167609600,           0,         500,          0,  # 135-139
                      0,         310,         260,           0,          0,  # 140-144
                    350,           0,           0,           0,        640,  # 145-149
                    100,         100,         100,         100,          0,  # 150-154
                      2,           0,        7200,           0,          0,  # 155-159
                    170,           6,           0,           0,          0,  # 160-164
                      0,           0,           0,           0,          0,  # 165-169
                      0,           0,           0,           0,          0,  # 170-174
                      0,           0,           0,           0,          0,  # 175-179
                      0,           0,           0,           0,          0,  # 180-184
                      0,           0,           0,           0,          0,  # 185-189
                      0,           0,           0,           0,          0,  # 190-194
                      0,           0,           0,           0,          0,  # 195-199
                      0,           0,           0,           0,          0,  # 200-204
                      0,           0,           0,           0,          0,  # 205-209
                      0,           0,           0,           0,          0,  # 210-214
                      0,           0,           0,           0,          0,  # 215-219
                      0,           0,           0,           0,          0,  # 220-224
                      0,           0,           0,           0,          0,  # 225-229
                      0,           0,           0,           0,          0,  # 230-234
                      0,           0,           0,           0,          0,  # 235-239
                      0,           0,           0,           0,          0,  # 240-244
                      0,           0,           0,           0,          0,  # 245-249
                      0,           0,           0,           0,          0,  # 250-254
                      0,           0,           0,           0,          0,  # 255-259
                      0,           0,           0,           0,          0,  # 260-264
                      0,           0,           0,           0,          0,  # 265-269
                      0,           0,           0,           0,          0,  # 270-274
                      0,           0,           0,           0,          0,  # 275-279
                      0,           0,           0,           0,          0,  # 280-284
                      0,           0,           0,           0,          0,  # 285-289
                      0,           0,           0,           0,          0,  # 290-294
                      0,           0,           0,           0,          0,  # 295-299
                      0,           0,           0,           0,          0,  # 300-304
                      0,           0,           0,           0,          0,  # 305-309
                      0,           0,           0,           0,          0,  # 310-314
                      0,           0,           0,           0,          0,  # 315-319
                      0,           0,           0,           0,          0,  # 320-324
                      0,           0,           0,           0,          0,  # 325-329
                      0,           0,           0,           0,          0,  # 330-334
                      0,           0,           0,           0,          0,  # 335-339
                      0,           0,           0,           0,          0,  # 340-344
                      0,           0,           0,           0,          0,  # 345-349
                      0,           0,           0,           0,          0,  # 350-354
                      0,           0,           0,           0,          0,  # 355-359
                      0,           0,           0,           0,          0,  # 360-364
                      0,           0,           0,           0,          0,  # 365-369
                      0,           0,           0,           0,          0,  # 370-374
                      0,           0,           0,           0,          0,  # 375-379
                      0,           0,           0,           0,          0,  # 380-384
                      0,           0,           0,           0,          0,  # 385-389
                      0,           0,           0,           0,          0,  # 390-394
                      0,           0,           0,           0,          0,  # 395-399
                      0,           0,           0,           0,          0,  # 400-404
                      0,           0,           0,           0,          0,  # 405-409
                      0,           0,           0,           0,          0,  # 410-414
                      0,           0,           0,           0,          0,  # 415-419
                      0,           0,           0,           0,          0,  # 420-424
                      0,           0,           0,           0,          0,  # 425-429
                      0,           0,           0,           0,          0,  # 430-434
                      0,           0,           0,           0,          0,  # 435-439
                      0,           0,           0,           0,          0,  # 440-444
                      0,           0,           0,           0,          0,  # 445-449
                      0,           0,           0,           0,          0,  # 450-454
                      0,           0,           0,           0,          0,  # 455-459
                      0,           0,           0,           0,          0,  # 460-464
                      0,           0,           0,           0,          0,  # 465-469
                      0,           0,           0,           0,          0,  # 470-474
                      0,           0,           0,           0,          0,  # 475-479
                      0,           0,           0,           0,          0,  # 480-484
                      0,           0,           0,           0,          0,  # 485-489
                      0,           0,           0,           0,          0,  # 490-494
                      0,           0,           0,           0,          0,  # 495-499
                      0,           0,           0,           0,          0,  # 500-504
                      0,           1,           0,           0,          0,  # 505-509
                      0,           0,           0,           0,          0,  # 510-514
                      0,           0,       18600,       23400,      25200,  # 515-519
                  28800,       42300,       46800,       63900,      72000,  # 520-524
                      0,           0,           0,           0,      25200,  # 525-529
                  28800,       42300,       46800,       63900,      72000,  # 530-534
                      0,           0,           0,           0,          0,  # 535-539
                      0,           0,           0,           0,          0,  # 540-544
                      0,           0,       18600,       23400,      25200,  # 545-549
                  28800,       42300,       46800,       63900,      72000,  # 550-554
                      0,           0,       18600,       23400,      25200,  # 555-559
                  28800,       42300,       46800,       63900,      72000,  # 560-564
                      0,           0,       18600,       23400,      25200,  # 565-569
                  28800,       42300,       46800,       63900,      72000,  # 570-574
                      0,           0,       18600,       23400,      25200,  # 575-579
                  28800,       42300,       46800,       63900,      72000,  # 580-584
                      0,           0,       18600,       23400,      25200,  # 585-589
                  28800,       42300,       46800,       63900,      72000,  # 590-594
                      0,           0,           0,           0,          0,  # 595-599
                      0,           0,           0,           0,          0,  # 600-604
                      0,           0,           0,           0,          0,  # 605-609
                      0,           0,           0,           0,      72000,  # 610-614
                      0,           0,           0,           0,          0,  # 615-619
                      0,           0,           0,           0,          0,  # 620-624
                      0,           0,           0,           0,          0,  # 625-629
                      0,           0,           0,           0,          0,  # 630-634
                      0,           0,           0,           0,          0,  # 635-639
                      0,           0,           0,           0,          0,  # 640-644
                      0,           0,           0,           0,          0,  # 645-649
                      0,           0,           0,           0,          0,  # 650-654
                      0,           0,           0,           0,          0,  # 655-659
                      0,           0,           0,           0,          0,  # 660-664
                      0,           0,           0,    20016475,   20016475,  # 665-669
                      0,           0,      804664,           0,      11284,  # 670-674
                      0,           0,           0,           0,          0,  # 675-679
                      0,           0,           0,           0,          0,  # 680-684
                      0,           0,           0,           0,          0,  # 685-689
                      0,         400,         400,  1167609600, 1167609600,  # 690-694
                      0,           0,           5,           8,          1,  # 695-699
                    150,           0,           1,          19,          8,  # 700-704
                      4,          -3,         -10,         -11,          4,  # 705-709
                    42,          76,          62,          31,         37,  # 710-714
                      0,           9,           9,           9,          9,  # 715-719
                      9,  1796582815,  1795612312,  1795707693, 1796021784,  # 720-724
            1796365583,           0,          10,    20015516,        956,  # 725-729
                      0,  1167609600,  1167609600,  1167609600, 1167609600,  # 730-734
            1167609600,         -20,         -20,         -20,          0,  # 735-739
                      0,           0,           0,           0,         16,  # 740-744
                      0,           0,           0,           0,          0,  # 745-749
                      1,        -256,         255,           0,          2,  # 750-754
                      0,           9,           6,           9,          3,  # 755-759
                      7,           0,           2,           2,         60,  # 760-764
                    100, -1062728445,           0,           0,          0,  # 765-769
                      0,           0,           0,           0,        310,  # 770-774
                    250,           0,           0,         350,          0,  # 775-779
                      1,           0,         100,         100,          0,  # 780-784
            1727367260,         -20,  1167609600,           0,          0,  # 785-789
                      0,           0,           0,           0,          0,  # 790-794
                      0,           0,           0,           0,          0,  # 795-799
                      0,           0,           0,           0,          0,  # 800-804
                      0,           0,           0,           0,          0,  # 805-809
                      0,           0,           0,           0,          0,  # 810-814
                      0,           0,           0,           0,          0,  # 815-819
                      0,           0,           0,           0,          0,  # 820-824
                      0,           0,           0,           0,          0,  # 825-829
                      0,           0,           0,           0,          0,  # 830-834
                      0,           0,           0,           0,          0,  # 835-839
                      0,           0,           0,           0,          0,  # 840-844
                      0,           0,           0,           0,          0,  # 845-849
                    120,         120,      843458,           0,    7926141,  # 850-854
                      0,           0,           0,           0,          0,  # 855-859
                      0,   224298085,           0,         590,        180,  # 860-864
                      3,       18000,         100,         100,          0,  # 865-869
                      0,           0,         100,           2,     290402,  # 870-874
                  1298,           2,           0,         410,      14540,  # 875-879
            1650905255,           0,           0,        1100,          0,  # 880-884
                      3,          20,         100,         180,          0,  # 885-889
                      0,           0,          20,          60,          3,  # 890-894
                      0,           0,           0,           0,          0,  # 895-899
                      0,           0,           0,           0,          0,  # 900-904
                      0,           0,           0,           0,          0,  # 905-909
                      0,           0,           0,           0,          0,  # 910-914
                      0,           0,           0,           0,          0,  # 915-919
                      0,           0,           0,           0,          0,  # 920-924
                      0,           0,           0,           0,          0,  # 925-929
                      0,           0,           0,           0,          0,  # 930-934
                      0,           0,           0,           0,          0,  # 935-939
                      0,           0,           0,           0,          0,  # 940-944
                      0,           0,           0,           0,          0,  # 945-949
                      0,           0,           0,           0,          0,  # 950-954
                      0,           0,           0,           0,          0,  # 955-959
                    100,         150,         230,         300,          0,  # 960-964
                      0,         190,          50,         116,          1,  # 965-969
                      1,           0,           0,         650,        250,  # 970-974
                      0,           1,           1,          60,        150,  # 975-979
                      0,           0,           0,           0,         13,  # 980-984
                    430,         450,         300,           0,          0,  # 985-989
                      0,           0,          60,         180,          0,  # 990-994
                      0,           0,           0,           0,          0,  # 995-999
                      0,           0,           0,           0,          0,  # 1000-1004
                      0,         100,           0,           0,        100,  # 1005-1009
                      0,           0,           0,           0,          0,  # 1010-1014
                      0,           0,           0,           0,          0,  # 1015-1019
                      8,           0,           0,           1,          1,  # 1020-1024
                    90,           0,           0,           0,          0,  # 1025-1029
                      0,           1,         100,           1,          1,  # 1030-1034
                    100,           1,         100,         100,          1,  # 1035-1039
                    100,         100,         100,           0,          0,  # 1040-1044
                      0,           0,          60,           2,          2,  # 1045-1049
                      2,           1,           0,          10,          0,  # 1050-1054
                      0,           0,          60,           0,          0,  # 1055-1059
                2299454,           0,          10,         100,          1,  # 1060-1064
                      0,           0,           0,           0,          0,  # 1065-1069
                      0,           0,         200,         200,        200,  # 1070-1074
                    450,         450,         450,           0,          0,  # 1075-1079
                      0,           0,           0,           0,          0,  # 1080-1084
                      0,           0,           0,           1,        650,  # 1085-1089
                    100,           0,           0,           0,          0,  # 1090-1094
                      0,           0,           0,           0,          0,  # 1095-1099
                      0,           0,           0,           0,          0,  # 1100-1104
                      0,           0,           0,           0,          0,  # 1105-1109
                      0,           0,           0,           0,         90,  # 1110-1114
                      0,           0,           0,           0,          0,  # 1115-1119
                    -20,          20,          20,           0,         50,  # 1120-1124
                      0,           1, -1062728447,           0,          0,  # 1125-1129
                    -1,          90,          90,          90,          0,  # 1130-1134
                      0,      682737,           0,           0,          0,  # 1135-1139
                      0,     1489920,       12937,           0,          0,  # 1140-1144
                      0,         550,        7200,           0,        220,  # 1145-1149
                      0,           0,           0,         100,       6518,  # 1150-1154
                      0,           0,           1,           1,         42,  # 1155-1159
                      0,           1,           0,           1,          1,  # 1160-1164
                    100,         100,         190,           1,        100,  # 1165-1169
                      1,           1,           0,           1,          0,  # 1170-1174
                      0,           0,           0,           0,          0,  # 1175-1179
                      1,         100,           1,         100,          1,  # 1180-1184
                      1,           1,         -20,          20,        -20,  # 1185-1189
                    20,         -20,          20,         -40,         30,  # 1190-1194
                    -30,          20,         -20,          20,              # 1195-1198
    )

    def __init__(self):
        """Initialize parameter definitions and their default register values."""
        self.definitions = PARAMETERS_DEFINITIONS
        self.register_bit_size = LUXTRONIK_CFI_REGISTER_BIT_SIZE
        self.data = list(self.DEFAULT_DATA)


class LuxtronikFakeVisiRawData(LuxtronikFakeBaseRawData):
    """Fake raw data vector for CFI visibilities."""

    DEFAULT_DATA = (
            1, 0, 1, 0, 0,  # 000-004
            0, 1, 0, 1, 0,  # 005-009
            0, 0, 0, 1, 1,  # 010-014
            1, 1, 1, 1, 0,  # 015-019
            0, 1, 1, 1, 1,  # 020-024
            1, 1, 0, 0, 1,  # 025-029
            1, 0, 0, 0, 1,  # 030-034
            1, 0, 0, 0, 1,  # 035-039
            0, 1, 1, 1, 0,  # 040-044
            0, 1, 0, 1, 1,  # 045-049
            1, 0, 0, 0, 1,  # 050-054
            1, 0, 1, 1, 1,  # 055-059
            1, 1, 1, 1, 0,  # 060-064
            1, 1, 1, 1, 0,  # 065-069
            0, 1, 1, 1, 1,  # 070-074
            1, 1, 1, 1, 1,  # 075-079
            1, 0, 0, 0, 1,  # 080-084
            0, 0, 1, 1, 1,  # 085-089
            1, 0, 1, 1, 1,  # 090-094
            0, 1, 0, 0, 0,  # 095-099
            0, 0, 0, 1, 1,  # 100-104
            0, 1, 1, 1, 1,  # 105-109
            1, 1, 0, 0, 0,  # 110-114
            0, 0, 1, 0, 1,  # 115-119
            1, 1, 1, 1, 0,  # 120-124
            0, 0, 0, 0, 0,  # 125-129
            1, 0, 1, 0, 0,  # 130-134
            0, 0, 0, 0, 0,  # 135-139
            0, 0, 1, 0, 1,  # 140-144
            1, 1, 1, 1, 1,  # 145-149
            0, 1, 1, 0, 0,  # 150-154
            0, 0, 0, 0, 0,  # 155-159
            1, 1, 1, 1, 1,  # 160-164
            1, 1, 0, 1, 1,  # 165-169
            1, 1, 1, 1, 1,  # 170-174
            1, 1, 1, 1, 0,  # 175-179
            1, 1, 1, 1, 0,  # 180-184
            0, 0, 0, 0, 0,  # 185-189
            0, 0, 0, 0, 0,  # 190-194
            1, 0, 0, 1, 1,  # 195-199
            1, 1, 0, 1, 1,  # 200-204
            0, 0, 1, 1, 1,  # 205-209
            1, 1, 1, 1, 1,  # 210-214
            0, 0, 1, 1, 0,  # 215-219
            1, 0, 1, 1, 1,  # 220-224
            1, 0, 0, 0, 0,  # 225-229
            0, 1, 0, 1, 1,  # 230-234
            1, 0, 1, 1, 0,  # 235-239
            0, 1, 0, 0, 1,  # 240-244
            0, 1, 1, 0, 1,  # 245-249
            0, 0, 1, 1, 1,  # 250-254
            0, 0, 0, 0, 0,  # 255-259
            0, 0, 0, 0, 0,  # 260-264
            0, 0, 0, 0, 0,  # 265-269
            0, 0, 0, 0, 0,  # 270-274
            0, 0, 0, 0, 1,  # 275-279
            0, 0, 0, 0, 0,  # 280-284
            0, 0, 1, 0, 1,  # 285-289
            1, 0, 1, 1, 1,  # 290-294
            1, 1, 0, 0, 0,  # 295-299
            1, 0, 1, 1, 1,  # 300-304
            0, 0, 0, 0, 0,  # 305-309
            0, 0, 0, 0, 1,  # 310-314
            0, 0, 0, 0, 0,  # 315-319
            0, 0, 1, 0, 0,  # 320-324
            0, 0, 0, 0, 0,  # 325-329
            1, 1, 0, 1, 1,  # 330-334
            1, 0, 0, 0, 0,  # 335-339
            1, 0, 1, 0, 1,  # 340-344
            0, 1, 1, 0, 0,  # 345-349
            0, 0, 0, 0, 0,  # 350-354
            0, 1, 0, 0, 0,  # 355-359
            0, 0, 1, 1, 1,  # 360-364
            0, 0, 0, 1, 1,  # 365-369
            0, 0, 1, 0, 0,  # 370-374
            0, 0, 0, 0, 0,  # 375-379
            0, 0, 0, 0, 0,  # 380-384
            1, 0, 0, 0, 0,  # 385-389
            0, 1, 0, 0, 0,  # 390-394
            0, 0, 0, 0, 0,  # 395-399
            0,              # 400-400
    )

    def __init__(self):
        """Initialize visibility definitions and their default register values."""
        self.definitions = VISIBILITIES_DEFINITIONS
        self.register_bit_size = LUXTRONIK_CFI_REGISTER_BIT_SIZE
        self.data = list(self.DEFAULT_DATA)


class LuxtronikFakeInpuRawData(LuxtronikFakeBaseRawData):
    """Fake raw data vector for SHI input registers."""

    DEFAULT_DATA = (
               0,  None,     5,     1, 32767,  # 000-004
            None, 32767, 32767,  None,  None,  # 005-009
            None,  None,  None,  None,  None,  # 010-014
            None,  None,  None,  None,  None,  # 015-019
            None,  None,  None,  None,  None,  # 020-024
            None,  None,  None,  None,  None,  # 025-029
            None,  None,  None,  None,  None,  # 030-034
            None,  None,  None,  None,  None,  # 035-039
            None,  None,  None,  None,  None,  # 040-044
            None,  None,  None,  None,  None,  # 045-049
            None,  None,  None,  None,  None,  # 050-054
            None,  None,  None,  None,  None,  # 055-059
            None,  None,  None,  None,  None,  # 060-064
            None,  None,  None,  None,  None,  # 065-069
            None,  None,  None,  None,  None,  # 070-074
            None,  None,  None,  None,  None,  # 075-079
            None,  None,  None,  None,  None,  # 080-084
            None,  None,  None,  None,  None,  # 085-089
            None,  None,  None,  None,  None,  # 090-094
            None,  None,  None,  None,  None,  # 095-099
             220,   150,   252,   560,   150,  # 100-104
             219, 32767,   115,    10,    18,  # 105-109
             188,   182,   640,   216,  None,  # 110-114
            None,  None,  None,  None,  None,  # 115-119
           32767, 32767,   300, 32767,   480,  # 120-124
            None,  None,  None,  None,  None,  # 125-129
            None,  None,  None,  None,  None,  # 130-134
            None,  None,  None,  None,  None,  # 135-139
           32767, 32767, 32767, 32767,  None,  # 140-144
            None,  None,  None,  None,  None,  # 145-149
             254,   345,   200,   450,  None,  # 150-154
            None,  None,  None,  None,  None,  # 155-159
             255,   345,   200,   450,  None,  # 160-164
            None,  None,  None,  None,  None,  # 165-169
            None,  None,  None,  None,  None,  # 170-174
            None,  None,  None,  None,  None,  # 175-179
            None,  None,  None,  None,  None,  # 180-184
            None,  None,  None,  None,  None,  # 185-189
            None,  None,  None,  None,  None,  # 190-194
            None,  None,  None,  None,  None,  # 195-199
            None,     0,     2,    20,    20,  # 200-204
               0,     0, 32767,  None,  None,  # 205-209
            None,  None,  None,  None,  None,  # 210-214
            None,  None,  None,  None,  None,  # 215-219
            None,  None,  None,  None,  None,  # 220-224
            None,  None,  None,  None,  None,  # 225-229
            None,  None,  None,  None,  None,  # 230-234
            None,  None,  None,  None,  None,  # 235-239
            None,  None,  None,  None,  None,  # 240-244
            None,  None,  None,  None,  None,  # 245-249
            None,  None,  None,  None,  None,  # 250-254
            None,  None,  None,  None,  None,  # 255-259
            None,  None,  None,  None,  None,  # 260-264
            None,  None,  None,  None,  None,  # 265-269
            None,  None,  None,  None,  None,  # 270-274
            None,  None,  None,  None,  None,  # 275-279
            None,  None,  None,  None,  None,  # 280-284
            None,  None,  None,  None,  None,  # 285-289
            None,  None,  None,  None,  None,  # 290-294
            None,  None,  None,  None,  None,  # 295-299
               0,     0,    15,  None,  None,  # 300-304
            None,  None,  None,  None,  None,  # 305-309
               1,  2738,     1,  2738,     0,  # 310-314
               0,     0,     0,     0,     0,  # 315-319
              12,  7677,    12,  6182,     0,  # 320-324
              41,     0,     0,     0,  1454,  # 325-329
            None,  None,  None,  None,  None,  # 330-334
            None,  None,  None,  None,  None,  # 335-339
            None,  None,  None,  None,  None,  # 340-344
            None,  None,  None,  None,  None,  # 345-349
               0,     1,     1,     1,     1,  # 350-354
               0,     0,  None,  None,  None,  # 355-359
               1, 32767,  None,  None,  None,  # 360-364
            None,  None,  None,  None,  None,  # 365-369
            None,  None,  None,  None,  None,  # 370-374
            None,  None,  None,  None,  None,  # 375-379
            None,  None,  None,  None,  None,  # 380-384
            None,  None,  None,  None,  None,  # 385-389
            None,  None,  None,  None,  None,  # 390-394
            None,  None,  None,  None,  None,  # 395-399
               3,    92,     2,  None,     0,  # 400-404
            5560,     0,  5560,     0,     0,  # 405-409
               0,     0,     0,     0,  None,  # 410-414
            None,     0,     0,  None,  None,  # 415-419
            None,  None,  None,  None,  None,  # 420-424
            None,  None,  None,  None,  None,  # 425-429
            None,  None,  None,  None,  None,  # 430-434
            None,  None,  None,  None,  None,  # 435-439
            None,  None,  None,  None,  None,  # 440-444
            None,  None,  None,  None,  None,  # 445-449
            None,  None,  None,  None,  None,  # 450-454
            None,  None,  None,  None,  None,  # 455-459
            None,  None,  None,  None,  None,  # 460-464
            None,  None,  None,  None,  None,  # 465-469
            None,  None,  None,  None,  None,  # 470-474
            None,  None,  None,  None,  None,  # 475-479
            None,  None,  None,  None,  None,  # 480-484
            None,  None,  None,  None,  None,  # 485-489
            None,  None,  None,  None,  None,  # 490-494
            None,  None,  None,  None,  None,  # 495-499
            32767, 32767, 32767,               # 500-502
    )

    def __init__(self):
        """Initialize input definitions and their default register values."""
        self.definitions = INPUTS_DEFINITIONS
        self.register_bit_size = LUXTRONIK_SHI_REGISTER_BIT_SIZE
        self.data = list(self.DEFAULT_DATA)


class LuxtronikFakeHoldRawData(LuxtronikFakeBaseRawData):
    """Fake raw data vector for SHI holding registers."""

    DEFAULT_DATA = (
                1,   150,     0,     0, None,  # 000-004
            32767, 32767, 32767, 32767, None,  # 005-009
            32767, 32767, 32767, 32767, None,  # 010-014
            32767, 32767, 32767,  None, None,  # 015-019
                1,   345,     0,     0, None,  # 020-024
            32767, 32767, 32767,  None, None,  # 025-029
                1,   345,     0,     0, None,  # 030-034
            32767, 32767, 32767,  None, None,  # 035-039
                0,   300,  None,  None, None,  # 040-044
             None,  None,  None,  None, None,  # 045-049
                0, 32767,     0,     0, None,  # 050-054
             None,  None,  None,  None, None,  # 055-059
            32767,  None,  None,  None, None,  # 060-064
                0,     0,     0,  None, None,  # 065-069
                0, 32767,                      # 070-071
    )

    def __init__(self):
        """Initialize holding definitions and their default register values."""
        self.definitions = HOLDINGS_DEFINITIONS
        self.register_bit_size = LUXTRONIK_SHI_REGISTER_BIT_SIZE
        self.data = list(self.DEFAULT_DATA)


class LuxtronikFakeRawData:
    """Container for fake CFI and SHI raw register vectors."""

    def __init__(self):
        """Create default raw data vectors for all supported register groups."""
        self.calculations = LuxtronikFakeCalcRawData()
        self.parameters = LuxtronikFakeParaRawData()
        self.visibilities = LuxtronikFakeVisiRawData()
        self.inputs = LuxtronikFakeInpuRawData()
        self.holdings = LuxtronikFakeHoldRawData()

    def reset(self):
        """Reset all data to their default values."""
        self.calculations.reset()
        self.parameters.reset()
        self.visibilities.reset()
        self.inputs.reset()
        self.holdings.reset()
