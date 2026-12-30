"""
THE WORDS AND WHEN: which card stands on the picture, in seconds of film. The
site's own clock is in screens of scroll; P(t) is the map between them (each
chapter keeps its length on the page, whatever its length in the film).
"""
import numpy as np

import timeline as TM

SPANS = dict(zip(TM.CH, [(0, 2.4), (2.4, 5.0), (5.0, 7.8), (7.8, 10.6), (10.6, 12.8), (12.8, 15.0), (15.0, 18.0), (18.0, 19.8), (19.8, 21.8), (21.8, 23.8), (23.8, 25.8), (25.8, 28.0), (28.0, 29.6)]))
_t = [TM.CH[c][0] for c in TM.CH] + [TM.END]
_p = [SPANS[c][0] for c in TM.CH] + [29.6]


def P(t):
    return float(np.interp(t, _t, _p))


def T(p):
    return float(np.interp(p, _p, _t))


# chapter, part, in, out, the title, the line under it
CARDS = [
    ("open", "main", 9.9, 12.7, "Every tile is a job someone wants done.", "They come in on the left. Watch where they fall off."),
    ("open", "beat", 13.0, 15.4, "This one is Sam’s. A new deck, 20 square metres.", ""),
    ("website", "main", 16.2, 22.8, "Your website is slow to load.", "Sam is on a phone, ready to ask for a quote."),
    ("website", "beat", 23.4, 27.0, "Sam waited. 53 of these 100 didn’t.", ""),
    ("inbox", "main", 29.6, 38.0, "Sam’s message waits all night.", "It arrived at 7:40pm. By morning it’s at the bottom of the pile."),
    ("inbox", "beat", 40.5, 42.9, "You reply at 9:13am. Eleven others have gone.", ""),
    # (One beat to a press, and none of them up while the camera goes from one to the next.)
    ("admin", "main", 45.0, 48.0, "You type the same details three times.", "Once in the spreadsheet."),
    ("admin", "main", 49.4, 51.55, "Again in the quote.", ""),
    ("admin", "main", 52.9, 54.6, "Again in the invoice.", ""),
    ("admin", "beat", 55.0, 57.7, "The deck is built, and Sam has paid.", ""),
    ("followup", "main", 58.6, 63.4, "Then nobody gets in touch again.", "No thank-you. No review request. No reminder when the deck needs oiling."),
    ("followup", "beat", 65.6, 68.2, "A year on, Sam needs you and can’t remember your name.", ""),
    ("you", "main", 72.0, 74.55, "And you turn the wheel by hand.", "Every enquiry, quote and invoice needs you at the desk, after hours."),
    ("you", "beat", 76.5, 78.85, "It only runs while you do.", ""),
    ("turn", "main", 80.8, 82.9, "Let go of the wheel.", ""),
    ("turn", "beat", 94.9, 98.7, "Same evening. Same customers. No gaps in the line.", ""),
    ("new-website", "main", 99.9, 101.6, "The page opens straight away.", "One clear button and three questions. Sam’s request is sent by 7:40pm."),
    ("new-ai", "main", 108.0, 113.2, "Sam gets a reply in one minute.", "An AI assistant offers Sam three visit times to choose from."),
    ("new-ai", "beat", 114.8, 117.0, "What it can’t answer, it hands to you.", ""),
    ("new-platform", "main", 120.4, 130.2, "The details are entered once.", "Sam’s answers fill in the booking, the quote and the invoice. You check the price and send."),
    # (While the year goes by there are no words: it is for looking at.)
    ("new-followup", "main", 132.0, 135.1, "Sam hears from you again.", "A thank-you and a review request."),
    ("new-followup", "beat", 139.9, 142.0, "A year on, your reminder arrives. Sam books again.", ""),
    ("new-you", "main", 145.8, 150.5, "You finish at six.", "New enquiries still get a reply tonight. The ones that need you wait until morning."),
]
# These stand at the lower left (the upper left is where the names go by, and the sheets).
LOW = {("new-ai", "beat"), ("new-platform", "main")}
# When the hall is light, the words are ink.
LIGHT = [(93.0, 114.2), (117.4, 160.0)]


def light(t):
    return any(a <= t < b for a, b in LIGHT)


def on(t):
    return [c for c in CARDS if c[2] <= t < c[3]]
