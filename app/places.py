"""The five areas, in the order the suburban train reaches them from Tambaram.

Each point is a public one: the area's railway station, or the town centre for Maraimalai
Nagar. No point here comes from a listing.
"""

# area: (Tamil name, latitude, longitude). Points are from OpenStreetMap. The Tamil names for
# Urapakkam and Kattankulathur still need checking by a Tamil reader.
STOPS = {
    "Urapakkam": ("ஊரப்பாக்கம்", 12.8673657, 80.0720222),
    "Guduvanchery": ("கூடுவாஞ்சேரி", 12.8452303, 80.0576503),
    "Potheri": ("பொத்தேரி", 12.8207567, 80.0368745),
    "Kattankulathur": ("காட்டாங்குளத்தூர்", 12.8055581, 80.0266339),
    "Maraimalai Nagar": ("மறைமலை நகர்", 12.7958223, 80.0269097),
}
GATE = (12.8231091, 80.0413256)
