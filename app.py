from datetime import date, time
from html import escape

import streamlit as st

from pawpal_system import Owner, Pet, Scheduler, Task

st.set_page_config(page_title="PawPal+", page_icon="🐾", layout="centered")
st.title("🐾 PawPal+")

if "owner" not in st.session_state:
    st.session_state.owner = Owner("Jordan", time(8, 0), time(12, 0))
if "scheduler" not in st.session_state:
    st.session_state.scheduler = Scheduler()

owner = st.session_state.owner
scheduler = st.session_state.scheduler

st.subheader("Owner")
owner.name = st.text_input("Owner name", value=owner.name, key="owner_name").strip()

availability_col1, availability_col2 = st.columns(2)
with availability_col1:
    available_start = st.time_input(
        "Available from", value=owner.available_start, key="available_start"
    )
with availability_col2:
    available_end = st.time_input(
        "Available until", value=owner.available_end, key="available_end"
    )

availability_valid = available_start < available_end
if availability_valid:
    owner.set_availability(available_start, available_end)
else:
    st.error("Availability end must be later than its start.")

preferred_task = st.text_input(
    "Preferred task (optional)",
    value=owner.preferences.get("preferred_task", ""),
    key="preferred_task",
)
owner.set_preference("preferred_task", preferred_task.strip())

st.subheader("Pets")
with st.form("add_pet_form"):
    pet_name = st.text_input("Pet name")
    species = st.selectbox("Species", ["dog", "cat", "other"])
    add_pet_submitted = st.form_submit_button("Add pet")

if add_pet_submitted:
    pet_name = pet_name.strip()
    if not pet_name:
        st.error("Enter a name for the pet.")
    elif any(pet.name.casefold() == pet_name.casefold() for pet in owner.pets):
        st.error("A pet with that name has already been added.")
    else:
        owner.add_pet(Pet(pet_name, species))
        st.success(f"Added {pet_name}.")

st.subheader("Care tasks")
if owner.pets:
    pet_index = st.selectbox(
        "Assign task to",
        range(len(owner.pets)),
        format_func=lambda index: (
            f"{owner.pets[index].name} ({owner.pets[index].species})"
        ),
        key="add_task_pet",
    )
    selected_pet = owner.pets[pet_index]

    activity_options = ["Create a new activity"]
    activity_templates: dict[str, Task] = {}
    for existing_task in selected_pet.tasks:
        repeat_label = (
            existing_task.frequency.capitalize()
            if existing_task.frequency != "none"
            else "One-time"
        )
        template_label = (
            f"{existing_task.title} · {existing_task.duration_minutes} min · "
            f"{existing_task.priority.capitalize()} · {repeat_label}"
        )
        if template_label not in activity_templates:
            activity_options.append(template_label)
            activity_templates[template_label] = existing_task

    selected_activity = st.selectbox(
        "Activity",
        activity_options,
        key="add_task_activity",
    )
    is_new_activity = selected_activity == "Create a new activity"

    with st.form("add_task_form"):
        task_col1, task_col2, task_col3 = st.columns(3)
        if is_new_activity:
            with task_col1:
                task_title = st.text_input("New activity name")
            with task_col2:
                duration = st.number_input(
                    "Duration (minutes)", min_value=1, max_value=240, value=20
                )
            with task_col3:
                priority = st.selectbox(
                    "Priority", ["low", "medium", "high"], index=2
                )
            frequency = st.selectbox("Repeat", ["Never", "Daily", "Weekly"])
        else:
            template = activity_templates[selected_activity]
            st.caption(
                f"Will add {template.title} for {template.duration_minutes} minutes "
                f"at {template.priority} priority."
            )
        add_task_submitted = st.form_submit_button("Add task")

    if add_task_submitted:
        if is_new_activity:
            task_title = task_title.strip()
            if not task_title:
                st.error("Enter a name for the activity.")
            else:
                selected_pet.add_task(
                    Task(
                        task_title,
                        int(duration),
                        priority,
                        frequency=(
                            frequency.lower() if frequency != "Never" else "none"
                        ),
                    )
                )
                st.success(f"Saved {task_title} for {selected_pet.name}.")
        else:
            template = activity_templates[selected_activity]
            selected_pet.add_task(
                Task(
                    template.title,
                    template.duration_minutes,
                    template.priority,
                    frequency=template.frequency,
                )
            )
            st.success(f"Added {template.title} to {selected_pet.name}'s tasks.")

    for pet in owner.pets:
        with st.expander(f"{pet.name} ({pet.species}) - {pet.task_count} tasks"):
            if pet.tasks:
                st.table(
                    [
                        {
                            "Activity": task.title,
                            "Duration": f"{task.duration_minutes} min",
                            "Priority": task.priority.capitalize(),
                            "Repeat": (
                                task.frequency.capitalize()
                                if task.frequency != "none"
                                else "One-time"
                            ),
                            "Status": "Complete" if task.completed else "Incomplete",
                        }
                        for task in pet.tasks
                    ]
                )
            else:
                st.caption("No care tasks added yet.")
else:
    st.info("Add a pet before adding care tasks.")

st.subheader("Today's schedule")
if not owner.pets:
    st.info("Add a pet and care tasks to generate a schedule.")
else:
    if st.button("Generate schedule", disabled=not availability_valid):
        st.session_state["schedule"] = scheduler.generate_schedule(
            owner, date.today()
        )

    schedule = st.session_state.get("schedule")
    if schedule is None:
        st.info("Generate today's schedule to see and manage its tasks here.")
    else:
        filter_col1, filter_col2 = st.columns(2)
        with filter_col1:
            status_label = st.selectbox(
                "Show schedule tasks",
                ["All", "Incomplete", "Complete"],
                key="schedule_status_filter",
            )
        with filter_col2:
            pet_label = st.selectbox(
                "Pet",
                ["All pets", *[pet.name for pet in owner.pets]],
                key="schedule_pet_filter",
            )

        completed_filter = {
            "All": None,
            "Incomplete": False,
            "Complete": True,
        }[status_label]
        pet_filter = None if pet_label == "All pets" else pet_label
        visible_entries = schedule.filter_entries(
            completed=completed_filter,
            pet_name=pet_filter,
        )

        if visible_entries:
            st.success(
                f"{len(visible_entries)} task(s) shown · "
                f"{sum(entry.task.duration_minutes for entry in visible_entries)} "
                "minutes shown"
            )
            for entry in visible_entries:
                check_col, time_col, task_col = st.columns([1.2, 1.1, 5])
                with check_col:
                    is_complete = st.checkbox(
                        "Complete",
                        value=entry.task.completed,
                        key=f"schedule_complete_{id(entry.task)}",
                    )

                if is_complete and not entry.task.completed:
                    entry.next_occurrence = entry.pet.complete_task(
                        entry.task, date.today()
                    )
                elif not is_complete and entry.task.completed:
                    entry.pet.reopen_task(entry.task, entry.next_occurrence)
                    entry.next_occurrence = None

                with time_col:
                    st.markdown(f"**{entry.start_time:%I:%M %p}**")
                with task_col:
                    label_style = (
                        "color: #888; text-decoration: line-through; opacity: 0.7;"
                        if entry.task.completed
                        else ""
                    )
                    st.markdown(
                        f'<div style="{label_style}">'
                        f"<strong>{escape(entry.pet.name)}</strong> · "
                        f"{escape(entry.task.title)} · "
                        f"{entry.task.duration_minutes} min · "
                        f"{escape(entry.reason)}</div>",
                        unsafe_allow_html=True,
                    )
        elif not schedule.entries and not schedule.unscheduled_tasks:
            st.info("No incomplete tasks were due when this schedule was generated.")
        elif schedule.entries:
            st.info("No schedule tasks match the selected filters.")

        if schedule.unscheduled_tasks:
            st.warning(
                "Could not fit: "
                + ", ".join(
                    f"{task.title} ({pet.name})"
                    for pet, task in schedule.unscheduled_tasks
                )
            )
