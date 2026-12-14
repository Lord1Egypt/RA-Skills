#!/usr/bin/env python3
"""Make the synthetic test sources (all names, places and bookings are invented). Needs openpyxl, reportlab,
python-docx and Pillow, which are only used to create fixtures, never by the skill itself."""
import os, csv
from email.message import EmailMessage

HERE = os.path.dirname(os.path.abspath(__file__))
F = os.path.join(HERE, "fixtures")
os.makedirs(F, exist_ok=True)

# 1. School timetable (CSV): weekly lessons, term dates and half term stated in a note row
with open(os.path.join(F, "timetable.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["Year 7 Blue - Spring term 2027 (4 Jan to 26 Mar, half term 15-19 Feb)"])
    w.writerow(["Day", "Start", "End", "Lesson", "Room"])
    w.writerows([["Monday", "09:00", "10:00", "Maths", "M4"], ["Monday", "13:00", "14:00", "Art", "A1"],
                 ["Wednesday", "10:15", "11:15", "Science", "Lab 2"], ["Friday", "14:00", "15:00", "PE", "Sports hall"]])

# 2. Shift rota (Excel): real date cells, an overnight shift across the clock change
from openpyxl import Workbook
from datetime import datetime, time
wb = Workbook()
ws = wb.active
ws.title = "Week 13"
ws.append(["The Copper Kettle - rota w/c 22 March 2027"])
ws.append(["Date", "Day", "Name", "Start", "Finish", "Role"])
rows = [("2027-03-22", "Mon", "Priya", "07:00", "15:00", "Open"), ("2027-03-22", "Mon", "Tom", "11:00", "19:00", "Floor"),
        ("2027-03-24", "Wed", "Ana", "15:00", "23:00", "Close"), ("2027-03-26", "Fri", "Priya", "07:00", "13:00", "Open"),
        ("2027-03-27", "Sat", "Tom", "22:00", "06:00", "Night bake"), ("2027-03-28", "Sun", "Ana", "09:00", "17:00", "Floor")]
for d, day, name, s, e, role in rows:
    ws.append([datetime.fromisoformat(d), day, name, time.fromisoformat(s), time.fromisoformat(e), role])
for r in range(3, 3 + len(rows)):
    ws.cell(r, 1).number_format = "dd/mm/yyyy"
    ws.cell(r, 4).number_format = "hh:mm"
    ws.cell(r, 5).number_format = "hh:mm"
wb.save(os.path.join(F, "rota.xlsx"))

# 3. Football fixtures (text PDF): weekday labels, no year on rows, one TBC, last match after the clocks change
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
c = canvas.Canvas(os.path.join(F, "fixtures.pdf"), pagesize=A4)
c.setFont("Helvetica-Bold", 14)
c.drawString(50, 800, "Riverside Rovers U12 - Spring 2027 fixtures")
c.setFont("Helvetica", 10)
c.drawString(50, 782, "All kick-offs 10:30 unless shown. Matches last 90 minutes. Arrive 30 minutes before.")
y = 755
for row in [("Sat 9 Jan", "10:30", "Northgate Juniors", "H", "Riverside Park pitch 2"),
            ("Sat 16 Jan", "11:00", "Eastfield Colts", "A", "Eastfield Rec"),
            ("Sat 23 Jan", "10:30", "Hillside FC", "H", "Riverside Park pitch 2"),
            ("Sat 6 Feb", "10:30", "Westbrook Wanderers", "A", "Westbrook School"),
            ("Sat 20 Mar", "TBC", "Cup semi-final", "", "TBC"),
            ("Sat 3 Apr", "10:30", "Northgate Juniors", "A", "Northgate Lane")]:
    for x, val in zip((50, 140, 190, 360, 390), row):
        c.drawString(x, y, val)
    y -= 18
c.save()

# 4. Conference agenda (HTML), US Eastern time
open(os.path.join(F, "agenda.html"), "w", encoding="utf-8").write("""<!doctype html><html><head><title>Main Street Makers Expo 2027</title>
<style>td{padding:4px}</style></head><body><h1>Main Street Makers Expo 2027</h1>
<p>Harbor Hall, Boston. Tuesday 13 April and Wednesday 14 April 2027. All times Eastern.</p>
<table><tr><th>Day</th><th>Time</th><th>Session</th><th>Room</th></tr>
<tr><td>Tue 13 Apr</td><td>9:00 AM - 9:45 AM</td><td>Opening keynote: Selling online on a shoestring</td><td>Main stage</td></tr>
<tr><td>Tue 13 Apr</td><td>11:00 AM - 12:00 PM</td><td>Workshop: Pricing handmade goods</td><td>Room B</td></tr>
<tr><td>Wed 14 Apr</td><td>2:30 PM - 3:15 PM</td><td>Panel: Getting into local shops</td><td>Main stage</td></tr>
</table></body></html>""")

# 5. Booking email (.eml): HTML body with a flight, plus an attached calendar from the hotel's system
ics = "\r\n".join(["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Lakeview Inn booking//EN", "BEGIN:VTIMEZONE", "TZID:America/Chicago",
                   "BEGIN:DAYLIGHT", "DTSTART:20270314T020000", "TZOFFSETFROM:-0600", "TZOFFSETTO:-0500", "TZNAME:CDT", "END:DAYLIGHT",
                   "END:VTIMEZONE", "BEGIN:VEVENT", "UID:LV-88213@lakeview.example", "DTSTAMP:20270201T120000Z",
                   "DTSTART;VALUE=DATE:20270603", "DTEND;VALUE=DATE:20270606", "SUMMARY:Lakeview Inn\\, Chicago (3 nights)",
                   "LOCATION:Lakeview Inn\\, 100 Example Drive\\, Chicago", "END:VEVENT", "END:VCALENDAR"]) + "\r\n"
m = EmailMessage()
m["Subject"] = "Your trip to Chicago - booking ref QX7Z2P"
m["From"] = "Example Travel <bookings@travel.example>"
m["To"] = "sam@example.com"
m["Date"] = "Mon, 01 Feb 2027 12:00:00 +0000"
m.set_content("Your trip to Chicago\n\nFlight EX123 London Heathrow (LHR) to Chicago O'Hare (ORD)\nThursday 3 June 2027\n"
              "Departs 09:40 (London time), arrives 12:25 (Chicago time)\n\nReturn flight EX124 ORD to LHR\nSunday 6 June 2027\n"
              "Departs 17:55 (Chicago time), arrives 07:50 on Monday 7 June (London time)\n\nHotel details are attached.")
m.add_alternative("<html><body><h2>Your trip to Chicago</h2><table><tr><th>Flight</th><th>Date</th><th>Departs</th><th>Arrives</th></tr>"
                  "<tr><td>EX123 LHR to ORD</td><td>Thu 3 Jun 2027</td><td>09:40 London</td><td>12:25 Chicago</td></tr>"
                  "<tr><td>EX124 ORD to LHR</td><td>Sun 6 Jun 2027</td><td>17:55 Chicago</td><td>07:50 London, Mon 7 Jun</td></tr></table>"
                  "<p>Hotel details are attached.</p></body></html>", subtype="html")
m.add_attachment(ics.encode("utf-8"), maintype="text", subtype="calendar", filename="hotel.ics")
open(os.path.join(F, "booking.eml"), "wb").write(bytes(m))

# 6. Club schedule (Word): monthly pattern stated in words, plus a one-off
import docx
d = docx.Document()
d.add_heading("Hillside Allotment Society - 2027 work parties", 1)
d.add_paragraph("Work parties run on the first Saturday of every month from February to November, 10:00 to 12:00, "
                "meeting at the main gate. No work party in August.")
t = d.add_table(rows=1, cols=3)
t.rows[0].cells[0].text, t.rows[0].cells[1].text, t.rows[0].cells[2].text = "Date", "Event", "Where"
r = t.add_row().cells
r[0].text, r[1].text, r[2].text = "Saturday 20 November 2027, 19:00-21:00", "AGM", "Village hall"
d.save(os.path.join(F, "allotment.docx"))

# 7. Screenshot of an appointment card (image)
from PIL import Image, ImageDraw
img = Image.new("RGB", (520, 220), "white")
g = ImageDraw.Draw(img)
g.text((20, 20), "Brightsmile Dental - appointment card", fill="black")
g.text((20, 70), "Patient: J. Example", fill="black")
g.text((20, 100), "Check-up: Tuesday 16 March 2027 at 3:40 pm (30 min)", fill="black")
g.text((20, 130), "Hygienist: Tuesday 16 March 2027 at 4:10 pm (20 min)", fill="black")
g.text((20, 170), "12 High Street, Exampleton", fill="black")
img.save(os.path.join(F, "appointment.png"))

# 8. A calendar file from another app with typical faults
open(os.path.join(F, "broken.ics"), "w", encoding="utf-8", newline="\n").write("\n".join([
    "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Some Booking Site//EN",
    "BEGIN:VEVENT", "UID:a1@example", "DTSTAMP:20270101T000000Z", "DTSTART;TZID=Eastern Standard Time:20270105T090000",
    "DTEND;TZID=Eastern Standard Time:20270105T100000", "SUMMARY:Call with supplier", "END:VEVENT",
    "BEGIN:VEVENT", "DTSTAMP:20270101T000000Z", "DTSTART:20270106T140000Z", "DTEND:20270106T130000Z", "SUMMARY:Delivery slot", "END:VEVENT",
    "BEGIN:VEVENT", "UID:a1@example", "DTSTAMP:20270101T000000Z", "DTSTART;VALUE=DATE:20270107", "SUMMARY:Stock take with a description that is long enough to need folding but was never folded by the app that wrote it", "END:VEVENT",
    "END:VCALENDAR", ""]))
print("fixtures written to", F)
