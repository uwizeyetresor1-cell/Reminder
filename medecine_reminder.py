import time
import threading
import os
from datetime import datetime, timedelta
import tkinter as tk
from tkinter import messagebox
from plyer import notification
from playsound import playsound
from twilio.rest import Client

# ---------------- TWILIO CREDENTIALS ----------------
TWILIO_SID = "ACd2d694fc693ed257220de8a2122fa87a"
TWILIO_TOKEN = "a20741df172492c041af6d67eccde0d1"
TWILIO_NUMBER = "+17652473632"  # Your Twilio number

# ---------------- SOUND & NOTIFICATION ----------------
def play_alarm():
    sound_file = os.path.join(os.path.dirname(__file__), "devotional-flute-67585-67794.mp3")
    try:
        playsound(sound_file, block=True)
    except Exception as e:
        print(f"⚠ Sound error: {e}")

def send_desktop_notification(med_name):
    current_time = datetime.now().strftime("%H:%M:%S")
    try:
        notification.notify(
            title="💊 Medicine Reminder",
            message=f"Time to take your medicine: {med_name} at {current_time}",
            timeout=10
        )
    except Exception as e:
        print(f"⚠ Desktop notification failed: {e}")
    print(f"✅ Reminder: Take {med_name} at {current_time}")

def send_sms(to_number, med_name):
    try:
        client = Client(TWILIO_SID, TWILIO_TOKEN)
        msg = client.messages.create(
            body=f"💊 Reminder: Time to take your medicine: {med_name}",
            from_=TWILIO_NUMBER,
            to=to_number
        )
        print(f"📩 SMS sent to {to_number} (SID: {msg.sid})")
    except Exception as e:
        print(f"⚠ Could not send SMS: {e}")

# ---------------- SCHEDULING HELPERS ----------------
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

def next_weekly_datetime(target_weekday_idx, hour, minute, now):
    today_idx = now.weekday()
    days_ahead = (target_weekday_idx - today_idx) % 7
    candidate = now.replace(hour=hour, minute=minute, second=0, microsecond=0) + timedelta(days=days_ahead)
    if candidate < now:
        candidate += timedelta(days=7)
    return candidate

def make_schedule_items(med_name, days, times):
    items = []
    now = datetime.now()
    for day_name in days:
        if day_name not in WEEKDAYS:
            continue
        widx = WEEKDAYS.index(day_name)
        for t in times:
            hour, minute = map(int, t.split(":"))
            dt_next = next_weekly_datetime(widx, hour, minute, now)
            items.append({"med": med_name, "time": dt_next})
    return items

# ---------------- MAIN APP ----------------
class MedicineReminderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("💊 Medicine Reminder")
        self.root.geometry("750x700")
        self.root.configure(bg="#F5F7FA")

        self.primary_color = "#4A90E2"
        self.secondary_color = "#ffffff"
        self.accent_color = "#50E3C2"
        self.text_color = "#333333"

        self.medicines = {}
        self.schedule = []
        self.running = False
        self.user_phone_number = None
        self.total_meds = 0
        self.current_med_index = 0

        self.selected_days_vars = {}
        self.times_list = []

        self.build_step1()

    # ---------------- STEP 1 ----------------
    def build_step1(self):
        for w in self.root.winfo_children():
            w.destroy()

        tk.Label(self.root, text="💊 Medicine Reminder Setup", font=("Helvetica", 20, "bold"),
                 bg=self.root["bg"], fg=self.primary_color).pack(pady=20)

        card = tk.Frame(self.root, bg=self.secondary_color, bd=1, relief="solid")
        card.pack(padx=20, pady=10, fill="x")

        tk.Label(card, text="Enter Number of Medicines:", font=("Helvetica", 12), bg=self.secondary_color,
                 fg=self.text_color).pack(anchor="w", padx=12, pady=(12, 0))
        self.num_meds_var = tk.StringVar()
        tk.Entry(card, textvariable=self.num_meds_var, font=("Helvetica", 12), bd=1, relief="solid").pack(fill="x", padx=12, pady=5)

        tk.Label(card, text="Enter Your Phone Number (+country code):", font=("Helvetica", 12),
                 bg=self.secondary_color, fg=self.text_color).pack(anchor="w", padx=12, pady=(10, 0))
        self.phone_number_var = tk.StringVar()
        tk.Entry(card, textvariable=self.phone_number_var, font=("Helvetica", 12), bd=1, relief="solid").pack(fill="x", padx=12, pady=5)

        tk.Button(self.root, text="Next ➜", bg=self.primary_color, fg=self.secondary_color, font=("Helvetica", 14),
                  command=self.go_to_step2, height=2, width=20, bd=0).pack(pady=20)

    def go_to_step2(self):
        try:
            total = int(self.num_meds_var.get().strip())
            if total <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Error", "⚠ Please enter a valid positive number of medicines.")
            return

        phone = self.phone_number_var.get().strip()
        if not (phone.startswith("+") and phone[1:].replace(" ", "").replace("-", "").isdigit()):
            messagebox.showerror("Error", "⚠ Enter a valid phone number like +14155552671.")
            return

        self.total_meds = total
        self.user_phone_number = phone
        self.current_med_index = 0
        self.build_step2()

    # ---------------- STEP 2 ----------------
    def build_step2(self):
        self.selected_days_vars = {}
        self.times_list = []

        for w in self.root.winfo_children():
            w.destroy()

        tk.Label(self.root, text=f"Medicine {self.current_med_index + 1} of {self.total_meds}", font=("Helvetica", 18, "bold"),
                 bg=self.root["bg"], fg=self.primary_color).pack(pady=20)

        card = tk.Frame(self.root, bg=self.secondary_color, bd=1, relief="solid")
        card.pack(padx=20, pady=10, fill="x")

        tk.Label(card, text="Medicine Name:", font=("Helvetica", 12), bg=self.secondary_color,
                 fg=self.text_color).grid(row=0, column=0, sticky="w", padx=12, pady=12)
        self.name_entry = tk.Entry(card, font=("Helvetica", 12), bd=1, relief="solid")
        self.name_entry.grid(row=0, column=1, sticky="ew", padx=12, pady=12)
        card.grid_columnconfigure(1, weight=1)

        tk.Label(card, text="Select Weekly Days:", font=("Helvetica", 12), bg=self.secondary_color,
                 fg=self.text_color).grid(row=1, column=0, sticky="w", padx=12, pady=(0, 12))
        days_frame = tk.Frame(card, bg=self.secondary_color)
        days_frame.grid(row=1, column=1, sticky="w", padx=12)
        for d in WEEKDAYS:
            v = tk.BooleanVar()
            self.selected_days_vars[d] = v
            tk.Checkbutton(days_frame, text=d, variable=v, bg=self.secondary_color, font=("Helvetica", 11)).pack(side="left", padx=4)

        tk.Label(self.root, text="Select Time (24h) and click 'Add Time':", font=("Helvetica", 12),
                 bg=self.root["bg"], fg=self.text_color).pack(anchor="w", padx=32, pady=(10, 0))
        tframe = tk.Frame(self.root, bg=self.root["bg"])
        tframe.pack(padx=32, pady=5, anchor="w")
        self.hour_var = tk.StringVar(value="08")
        self.minute_var = tk.StringVar(value="00")
        tk.Spinbox(tframe, from_=0, to=23, wrap=True, textvariable=self.hour_var, width=5, format="%02.0f",
                   font=("Helvetica", 12)).pack(side="left")
        tk.Label(tframe, text=":", font=("Helvetica", 12), bg=self.root["bg"]).pack(side="left")
        tk.Spinbox(tframe, from_=0, to=59, wrap=True, textvariable=self.minute_var, width=5, format="%02.0f",
                   font=("Helvetica", 12)).pack(side="left", padx=(0, 6))
        tk.Button(tframe, text="Add Time", bg=self.accent_color, fg=self.secondary_color, font=("Helvetica", 12),
                  command=self.add_time, bd=0).pack(side="left", padx=6)

        self.times_listbox = tk.Listbox(self.root, height=5, font=("Helvetica", 12))
        self.times_listbox.pack(fill="x", padx=32, pady=(0, 10))

        tk.Button(self.root, text="Save & Next Medicine", bg=self.primary_color, fg=self.secondary_color,
                  font=("Helvetica", 14), command=self.save_medicine, height=2, width=25, bd=0).pack(pady=20)

    def add_time(self):
        t = f"{self.hour_var.get().zfill(2)}:{self.minute_var.get().zfill(2)}"
        if t not in self.times_list:
            self.times_list.append(t)
            self.times_listbox.insert(tk.END, t)

    def save_medicine(self):
        name = self.name_entry.get().strip()
        if not name or not any(v.get() for v in self.selected_days_vars.values()) or not self.times_list:
            messagebox.showerror("Error", "⚠ Fill all medicine details.")
            return

        days = [d for d, v in self.selected_days_vars.items() if v.get()]
        self.medicines[name] = {"days": days, "times": self.times_list[:]}

        self.current_med_index += 1
        if self.current_med_index < self.total_meds:
            self.build_step2()
        else:
            self.build_summary()

    # ---------------- STEP 3 ----------------
    def build_summary(self):
        for w in self.root.winfo_children():
            w.destroy()

        tk.Label(self.root, text="All Medicines Added!", font=("Helvetica", 18, "bold"),
                 bg=self.root["bg"], fg=self.primary_color).pack(pady=20)

        canvas = tk.Canvas(self.root, bg=self.root["bg"], highlightthickness=0)
        canvas.pack(side="left", fill="both", expand=True, padx=20)
        scrollbar = tk.Scrollbar(self.root, orient="vertical", command=canvas.yview)
        scrollbar.pack(side="right", fill="y")
        canvas.configure(yscrollcommand=scrollbar.set)
        frame = tk.Frame(canvas, bg=self.root["bg"])
        canvas.create_window((0, 0), window=frame, anchor="nw")

        for med, info in self.medicines.items():
            card = tk.Frame(frame, bg=self.secondary_color, bd=1, relief="solid")
            card.pack(pady=10, fill="x")
            tk.Label(card, text=med, font=("Helvetica", 14, "bold"), bg=self.secondary_color,
                     fg=self.text_color).pack(anchor="w", padx=12, pady=(8, 4))
            tk.Label(card, text=f"Days: {', '.join(info['days'])}", font=("Helvetica", 12),
                     bg=self.secondary_color, fg=self.text_color).pack(anchor="w", padx=12)
            tk.Label(card, text=f"Times: {', '.join(info['times'])}", font=("Helvetica", 12),
                     bg=self.secondary_color, fg=self.text_color).pack(anchor="w", padx=12, pady=(0, 8))

        frame.update_idletasks()
        canvas.config(scrollregion=canvas.bbox("all"))

        btns = tk.Frame(self.root, bg=self.root["bg"])
        btns.pack(pady=20)
        tk.Button(btns, text="Start Reminders", bg=self.primary_color, fg=self.secondary_color,
                  font=("Helvetica", 14), command=self.start_reminders, height=2, width=18, bd=0).pack(side="left", padx=10)
        tk.Button(btns, text="Stop Reminders", bg="#D0021B", fg=self.secondary_color,
                  font=("Helvetica", 14), command=self.stop_reminders, height=2, width=18, bd=0).pack(side="left", padx=10)

    # ---------------- SCHEDULING ----------------
    def build_schedule(self):
        self.schedule.clear()
        for med, info in self.medicines.items():
            self.schedule.extend(make_schedule_items(med, info["days"], info["times"]))
        self.schedule.sort(key=lambda it: it["time"])

    def start_reminders(self):
        if self.running or not self.medicines:
            return
        self.build_schedule()
        if not self.schedule:
            return
        self.running = True
        threading.Thread(target=self.reminder_loop, daemon=True).start()
        messagebox.showinfo("Started", "Reminders started successfully.")

    def stop_reminders(self):
        self.running = False
        messagebox.showinfo("Stopped", "Reminders stopped.")

    def reminder_loop(self):
        while self.running:
            now = datetime.now()
            due = [it for it in self.schedule if it["time"] <= now]
            if due:
                for it in due:
                    med_name = it["med"]
                    send_desktop_notification(med_name)
                    threading.Thread(target=play_alarm).start()
                    send_sms(self.user_phone_number, med_name)
                    it["time"] += timedelta(days=7)
                self.schedule.sort(key=lambda x: x["time"])
            time.sleep(5)

# ---------------- RUN APP ----------------
if __name__ == "__main__":
    root = tk.Tk()
    app = MedicineReminderApp(root)
    root.mainloop()
