"""The four areas, in the order the suburban train reaches them from Tambaram.

Each point is the area's railway station. No point here comes from a listing.
"""

# area: (Tamil name, latitude, longitude). Points are from OpenStreetMap. The Tamil names for
# Urapakkam and Kattankulathur still need checking by a Tamil reader.
STOPS = {
    "Urapakkam": ("ஊரப்பாக்கம்", 12.8673657, 80.0720222),
    "Guduvanchery": ("கூடுவாஞ்சேரி", 12.8452303, 80.0576503),
    "Potheri": ("பொத்தேரி", 12.8207567, 80.0368745),
    "Kattankulathur": ("காட்டாங்குளத்தூர்", 12.8055581, 80.0266339),
}
SHORT = {"Abode Valley": "Abode", "DCC Aishwarya": "Aishwarya", "Estancia": "Estancia"}
# What each home is, for someone who has never heard of it. HOMES is the order they are offered in.
OTHER, HOSTEL = "Another flat", "Campus hostel"
ABOUT = {
    "Abode Valley": "Private flats, 0.8 km from the gate. Usually 5 people share one.",
    "Estancia": "Private flats, 1.1 km from the gate. Usually 6 people share a 3-bedroom one.",
    "DCC Aishwarya": "Private flats, 1.7 km from the gate. Usually 4 people share a 2-bedroom one.",
    OTHER: "Any other flat or house that you rent with friends.",
    HOSTEL: "A room in one of the university's own hostels, with the mess.",
}
HOMES = list(ABOUT)
GATE = (12.8231091, 80.0413256)
