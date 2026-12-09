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

	# Add tasks out of order so the sorting helper's result is easy to see.
	mochi.add_task(Task("Morning walk", 30, "high", time="09:00"))
	mochi.add_task(Task("Breakfast", 10, "medium", time="08:00"))
	luna.add_task(Task("Medication", 5, "high", time="08:30"))
	luna.add_task(Task("Playtime", 20, "low", time="10:00"))
	luna.add_task(Task("Nail trim", 15, "low", time="11:00", completed=True))

	scheduler = Scheduler()
	today = date.today()

	print("Tasks sorted by time:")
	for pet, task in owner.sort_tasks_by_time():
		status = "complete" if task.completed else "incomplete"
		print(f"  {task.time} - {pet.name}: {task.title} ({status})")

	print("\nCompleted tasks:")
	for pet, task in owner.filter_tasks(completed=True):
		print(f"  {pet.name}: {task.title}")

	print("\nMochi's tasks:")
	for pet, task in owner.sort_tasks_by_time(
		owner.filter_tasks(pet_name="Mochi")
	):
		print(f"  {task.time} - {task.title}")

	print(f"Today's Schedule - {today:%B %d, %Y}")
	schedule = scheduler.generate_schedule(owner, today)

	# All pets use one timeline because the owner has one shared availability window.
	for entry in schedule.entries:
		print(
			f"  {entry.start_time:%I:%M %p} - {entry.pet.name}: "
			f"{entry.task.title} ({entry.task.duration_minutes} min, {entry.reason})"
		)

	for pet, task in schedule.unscheduled_tasks:
		print(f"  Not scheduled for {pet.name}: {task.title}")


if __name__ == "__main__":
	main()
