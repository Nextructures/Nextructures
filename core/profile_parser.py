import re

def parse_profile_dimensions(profile_name: str) -> dict:
    """Parse profile designation string into geometric dimensions.
    
    Returns dict with keys:
      - 'type': str - One of 'I', 'SHS', 'RHS', 'CHS', 'PL', 'L', 'C', 'T', 'Z', 'FB', 'UNKNOWN'
      - For I-shapes (HEA, HEB, HEM, IPE, W, UB, UC): 'd', 'bf', 'tf', 'tw'
      - For SHS: 'side', 't'
      - For RHS: 'h', 'b', 't'
      - For CHS: 'od', 't'
      - For PL: 't' (thickness), 'w' optional
      - For FB: 'w', 't'
      - For L: 'a', 'b', 't'
      - For C/UPN: 'd', 'bf', 'tf', 'tw'
    """
    name = profile_name.upper().replace(' ', '').replace('*', 'X')

    hea_lookup = {
        100: (96, 100, 8, 5),
        120: (114, 120, 8, 5),
        140: (133, 140, 8.5, 5.5),
        160: (152, 160, 9, 6),
        180: (171, 180, 9.5, 6),
        200: (190, 200, 10, 6.5),
        220: (210, 220, 11, 7),
        240: (230, 240, 12, 7.5),
        260: (250, 260, 12.5, 7.5),
        280: (270, 280, 13, 8),
        300: (290, 300, 14, 8.5),
        320: (310, 300, 15.5, 9),
        340: (330, 300, 16.5, 9.5),
        360: (350, 300, 17.5, 10),
        400: (390, 300, 19, 11),
        450: (440, 300, 21, 11.5),
        500: (490, 300, 23, 12),
        550: (540, 300, 24, 12.5),
        600: (590, 300, 25, 13),
        650: (640, 300, 26, 13.5),
        700: (690, 300, 27, 14.5),
        800: (790, 300, 28, 15),
        900: (890, 300, 30, 16),
        1000: (990, 300, 31, 16.5)
    }
    
    heb_lookup = {
        100: (100, 100, 10, 6),
        120: (120, 120, 11, 6.5),
        140: (140, 140, 12, 7),
        160: (160, 160, 13, 8),
        180: (180, 180, 14, 8.5),
        200: (200, 200, 15, 9),
        220: (220, 220, 16, 9.5),
        240: (240, 240, 17, 10),
        260: (260, 260, 17.5, 10),
        280: (280, 280, 18, 10.5),
        300: (300, 300, 19, 11),
        320: (320, 300, 20.5, 11.5),
        340: (340, 300, 21.5, 12),
        360: (360, 300, 22.5, 12.5),
        400: (400, 300, 24, 13.5),
        450: (450, 300, 26, 14),
        500: (500, 300, 28, 14.5),
        550: (550, 300, 29, 15),
        600: (600, 300, 30, 15.5),
        650: (650, 300, 31, 16),
        700: (700, 300, 32, 17),
        800: (800, 300, 33, 17.5),
        900: (900, 300, 35, 18.5),
        1000: (1000, 300, 36, 19)
    }
    
    ipe_lookup = {
        80: (80, 46, 5.2, 3.8),
        100: (100, 55, 5.7, 4.1),
        120: (120, 64, 6.3, 4.4),
        140: (140, 73, 6.9, 4.7),
        160: (160, 82, 7.4, 5.0),
        180: (180, 91, 8.0, 5.3),
        200: (200, 100, 8.5, 5.6),
        220: (220, 110, 9.2, 5.9),
        240: (240, 120, 9.8, 6.2),
        270: (270, 135, 10.2, 6.6),
        300: (300, 150, 10.7, 7.1),
        330: (330, 160, 11.5, 7.5),
        360: (360, 170, 12.7, 8.0),
        400: (400, 180, 13.5, 8.6),
        450: (450, 190, 14.6, 9.4),
        500: (500, 200, 16.0, 10.2),
        550: (550, 210, 17.2, 11.1),
        600: (600, 220, 19.0, 12.0)
    }

    match = re.match(r'^(HEA|HEB|IPE)(\d+)$', name)
    if match:
        family = match.group(1)
        size = int(match.group(2))
        
        lookup = None
        if family == 'HEA': lookup = hea_lookup
        elif family == 'HEB': lookup = heb_lookup
        elif family == 'IPE': lookup = ipe_lookup
        
        if lookup and size in lookup:
            d, bf, tf, tw = lookup[size]
            return {'type': 'I', 'd': float(d), 'bf': float(bf), 'tf': float(tf), 'tw': float(tw)}
        else:
            return {'type': 'I', 'd': float(size), 'bf': float(size)/2.0, 'tf': max(8.0, size*0.04), 'tw': max(5.0, size*0.025)}
            
    match = re.match(r'^W(\d+(?:\.\d+)?)X(\d+(?:\.\d+)?)$', name)
    if match:
        d = float(match.group(1)) * 25.4
        return {'type': 'I', 'd': d, 'bf': d/2, 'tf': d*0.05, 'tw': d*0.03}
        
    match = re.match(r'^(?:SHS|KKR|VKR)(\d+(?:\.\d+)?)X(\d+(?:\.\d+)?)(?:X(\d+(?:\.\d+)?))?$', name)
    if match:
        if match.group(3):
            d1 = float(match.group(1))
            d2 = float(match.group(2))
            t = float(match.group(3))
            if d1 == d2:
                return {'type': 'SHS', 'side': d1, 't': t}
            else:
                return {'type': 'RHS', 'h': d1, 'b': d2, 't': t}
        else:
            side = float(match.group(1))
            return {'type': 'SHS', 'side': side, 't': float(match.group(2))}
        
    match = re.match(r'^(?:RHS|HSS)(\d+(?:\.\d+)?)X(\d+(?:\.\d+)?)X(\d+(?:\.\d+)?)$', name)
    if match:
        return {'type': 'RHS', 'h': float(match.group(1)), 'b': float(match.group(2)), 't': float(match.group(3))}
        
    match = re.match(r'^CHS(\d+(?:\.\d+)?)X(\d+(?:\.\d+)?)$', name)
    if match:
        return {'type': 'CHS', 'od': float(match.group(1)), 't': float(match.group(2))}
        
    match = re.match(r'^PL(\d+(?:\.\d+)?)(?:X(\d+(?:\.\d+)?))?(?:X(\d+(?:\.\d+)?))?$', name)
    if match:
        t = float(match.group(1))
        res = {'type': 'PL', 't': t}
        if match.group(2):
            res['w'] = float(match.group(2))
        if match.group(3):
            res['l'] = float(match.group(3))
        return res
        
    match = re.match(r'^FB(\d+(?:\.\d+)?)X(\d+(?:\.\d+)?)$', name)
    if match:
        return {'type': 'FB', 'w': float(match.group(1)), 't': float(match.group(2))}
        
    match = re.match(r'^L(\d+(?:\.\d+)?)X(\d+(?:\.\d+)?)X(\d+(?:\.\d+)?)$', name)
    if match:
        return {'type': 'L', 'a': float(match.group(1)), 'b': float(match.group(2)), 't': float(match.group(3))}
        
    match = re.match(r'^(?:UPN|C)(\d+(?:\.\d+)?)$', name)
    if match:
        size = float(match.group(1))
        return {'type': 'C', 'd': size, 'bf': size/2.0, 'tf': max(8.0, size*0.04), 'tw': max(5.0, size*0.025)}
        
    return {'type': 'UNKNOWN'}
