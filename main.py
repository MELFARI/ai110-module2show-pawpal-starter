from datetime import date, time

from pawpal_system import Owner, Pet, Scheduler, Task


def main() -> None:
	owner = Owner(
		name="Jordan",
		available_start=time(8, 0),
		available_end=time(12, 0),
		preferences={"preferred_task": "Morning walk"},
	)

	mochi = Pet(name="Mochi", species="dog")
	luna = Pet(name="Luna", species="cat")
	owner.add_pet(mochi)
	owner.add_pet(luna)

	mochi.add_task(Task("Morning walk", 30, "high"))
	mochi.add_task(Task("Breakfast", 10, "medium"))
	luna.add_task(Task("Medication", 5, "high"))
	luna.add_task(Task("Playtime", 20, "low"))

	scheduler = Scheduler()
	today = date.today()

	print(f"Today's Schedule - {today:%B %d, %Y}")
	for pet in owner.pets:
		schedule = scheduler.generate_schedule(owner, pet, today)
		print(f"\n{pet.name} ({pet.species})")

		for entry in schedule.entries:
			print(
				f"  {entry.start_time:%I:%M %p} - {entry.task.title} "
				f"({entry.task.duration_minutes} min, {entry.reason})"
			)

		for task in schedule.unscheduled_tasks:
			print(f"  Not scheduled: {task.title}")


if __name__ == "__main__":
	main()
