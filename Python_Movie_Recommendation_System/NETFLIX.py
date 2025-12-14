import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk
from tkinter import filedialog

from auth import User
from movie_manager import Movie


def change_property(property, user_details_window):
    global user

    change_property_window = tk.Toplevel(root)
    change_property_window.title(f"Change {property}")
    change_property_window.configure(bg="#1c1c1c")
    change_property_window.resizable(False, False)
    center_window(change_property_window, 370, 290)

    tk.Label(change_property_window, text=f"New {property}:", fg="white", bg="#1c1c1c", font=("Helvetica", 14)).grid(row=0,
                                                                                                                     column=0,
                                                                                                                     padx=10,
                                                                                                                     pady=20,
                                                                                                                     sticky="w")
    new_property_entry = tk.Entry(change_property_window, font=("Helvetica", 12))
    new_property_entry.grid(row=0, column=1, padx=10, pady=20, sticky="e")

    def save_property():
        new_property = new_property_entry.get().strip()
        if not new_property:
            change_status_label.config(text="Fields cannot be empty!", fg="red")
            return

        if property == "username" or property == "email":
            result = user.check_property(property, new_property)
            if result[0] > 0:
                change_status_label.config(text=f"{property} already exists!", fg="red")
                return

        if property == "email":
            new_user = User(new_property, user.password)
            if not new_user.is_valid_email():
                change_status_label.config(text="Invalid email format!", fg="red")
                return

        if property == "password":
            new_user = User(user.email, new_property)
            if not new_user.is_valid_password():
                change_status_label.config(
                    text="Password must be 8+ chars,\nincl. uppercase, lowercase, digit, special char.", fg="red")
                return
        if property == "password":
            user.password = new_property
            hashed_password = user.hash_password()
            user.password = hashed_password
            user.update_property(property, user.user_id, hashed_password)
        else:
            if property == "username":
                user.username = new_property
            elif property == "email":
                user.email = new_property

            user.update_property(property, user.user_id, new_property)

        change_property_window.destroy()

        show_user_details(previous_window=user_details_window)

    change_status_label = tk.Label(change_property_window, text="", fg="white", bg="#1c1c1c", font=("Helvetica", 12))
    change_status_label.grid(row=1, column=0, columnspan=2)
    tk.Button(change_property_window, text="Save", command=save_property, bg="green", fg="white", font=("Helvetica", 14),
              width=15).grid(row=2, column=0, padx=10, pady=20, columnspan=2)


def change_profile_image(user_details_window):
    global user

    filepath = filedialog.askopenfilename(
        title="Select Profile Picture",
        filetypes=[("Image Files", "*.png *.jpg *.jpeg *.gif")]
    )
    if not filepath:
        return

    User.update_profile_image(user.user_id, filepath)
    user.profile_image = filepath
    show_user_details(previous_window=user_details_window)


def show_movie_details(movie_id):
    details_window = tk.Toplevel(root)
    details_window.title("Movie Details")
    details_window.configure(bg="#1c1c1c")
    center_window(details_window, 900, 450)
    details_window.resizable(False, False)

    movie_data = Movie.get_movie_details(movie_id)

    if not movie_data:
        tk.Label(details_window, text="Movie not found.", fg="white", bg="#1c1c1c", font=("Helvetica", 14)).pack(
            pady=20)
        return

    title, overview, genre, release_date, runtime, vote_average, movie_image, cast, director, production_companies, production_countries = movie_data

    main_frame = tk.Frame(details_window, bg="#1c1c1c")
    main_frame.pack(fill="both", expand=True, padx=20, pady=20)

    left_frame = tk.Frame(main_frame, bg="#1c1c1c")
    left_frame.pack(side="left", fill="y", padx=20)

    image = Movie.download_image(movie_image, 200, 300)
    photo = ImageTk.PhotoImage(image)

    image_label = tk.Label(left_frame, image=photo, bg="#1c1c1c")
    image_label.image = photo
    image_label.pack(pady=10)

    info_font = ("Helvetica", 12)
    info_left_items = [
        f"Release Date: {release_date}" if release_date else "Release Date: N/A",
        f"Runtime: {runtime // 60}h {runtime % 60}min" if runtime else "Runtime: N/A",
        f"Vote Average: {vote_average}/10" if vote_average else "Vote Average: N/A"
    ]

    for info in info_left_items:
        tk.Label(left_frame, text=info, fg="white", bg="#1c1c1c", font=info_font).pack(pady=2)

    right_frame = tk.Frame(main_frame, bg="#1c1c1c")
    right_frame.pack(side="left", fill="both", expand=True, padx=20)

    title_font = ("Helvetica", 18, "bold")
    label_font = ("Helvetica", 13)

    info_right_items = [
        f"{overview}" if overview else "Overview: N/A",
        f"Genres: {genre}" if genre else "Genres: N/A",
        f"Cast: {cast}" if cast else "Cast: N/A",
        f"Director: {director}" if director else "Director: N/A",
        f"Production Companies: {production_companies}" if production_companies else "Production Companies: N/A"
                                                                                     f"Production Countries: {production_countries}" if production_countries else "Production Countries: N/A"
    ]

    tk.Label(right_frame, text=title, font=title_font, fg="white", bg="#1c1c1c", anchor="w").pack(anchor="w",
                                                                                                  pady=(0, 10))
    for info in info_right_items:
        tk.Label(right_frame, text=info, wraplength=550, justify="left", fg="white", bg="#1c1c1c",
                 font=label_font).pack(anchor="w", pady=5)


def toggle_favorite(movie_id, button):
    global user

    existing_favorite = Movie.get_favourite(user.user_id, movie_id)

    if existing_favorite:
        Movie.delete_from_favourites(user.user_id, movie_id)
        button.config(text="Add to Favorites", bg="green", command=lambda: toggle_favorite(movie_id, button))
    else:
        Movie.add_to_favourites(user.user_id, movie_id)
        button.config(text="Remove from Favorites", bg="red", command=lambda: toggle_favorite(movie_id, button))


def create_movie_grid(parent, movies, label_text, movie_row, movie_frames):
    global user

    widgets = []

    font_title = ("Helvetica", 16, "bold")
    font_label = ("Helvetica", 14)
    font_button = ("Helvetica", 10, "bold")

    label = tk.Label(parent, text=label_text, font=font_title, background="#1c1c1c", foreground="white")
    label.grid(row=movie_row, column=0, padx=30, pady=20, sticky="w")
    widgets.append(label)

    grid_frame = tk.Frame(parent, bg="#1c1c1c")
    grid_frame.grid(row=movie_row + 1, column=0, columnspan=6, sticky="w", padx=10)
    widgets.append(grid_frame)

    for i, movie_data in enumerate(movies):
        movie_id, movie_title, movie_image = movie_data

        image = Movie.download_image(movie_image, 150, 225)
        photo = ImageTk.PhotoImage(image)

        movie_frame = tk.Frame(grid_frame, bg="#1c1c1c")
        movie_frame.grid(row=i // movie_frames, column=i % movie_frames, padx=12, pady=15)

        movie_button = tk.Button(movie_frame, image=photo, borderwidth=0, bg="#1c1c1c", activebackground="#333",
                                 command=lambda mid=movie_id: show_movie_details(mid))
        movie_button.image = photo
        movie_button.pack()

        title_label = tk.Label(movie_frame, text=movie_title, wraplength=150, fg="white", bg="#1c1c1c", font=font_label,
                               anchor="n", height=2)
        title_label.pack(pady=5)

        if user.role == 'user':
            favorite_movies = Movie.get_favourites_ids(user.user_id)

            if movie_id in favorite_movies:
                button_text = "Remove from Favorites"
                button_color = "red"
            else:
                button_text = "Add to Favorites"
                button_color = "green"

            fav_button = tk.Button(movie_frame, text=button_text, bg=button_color, fg="white", font=font_button,
                                   width=20)
            fav_button.pack(pady=20)
            fav_button.config(command=lambda mid=movie_id, btn=fav_button: toggle_favorite(mid, btn))

        if user.role == 'administrator':
            update_button = tk.Button(movie_frame, text="Update", bg="orange", fg="white", font=font_button, width=20,
                                      command=lambda mid=movie_id: update_movie(mid))
            update_button.pack(pady=5)
            delete_button = tk.Button(movie_frame, text="Delete", bg="red", fg="white", font=font_button, width=20,
                                      command=lambda mid=movie_id: delete_movie(mid))
            delete_button.pack(pady=5)

    return widgets


def search_movies():
    global popular_movies_widgets, recent_movies_widgets, recommended_movies_widgets, search_movies_widgets

    input_title = search_entry.get().lower().strip()
    if not input_title:
        return

    for widget in popular_movies_widgets + recent_movies_widgets + recommended_movies_widgets + search_movies_widgets:
        widget.destroy()

    popular_movies_widgets.clear()
    recent_movies_widgets.clear()
    recommended_movies_widgets.clear()
    search_movies_widgets.clear()

    movie_id_to_search = Movie.find_closet_movie_id(input_title)

    if movie_id_to_search:
        similar_movies_data = Movie.get_similar_movies_data(movie_id_to_search, 12)
        if similar_movies_data:
            similar_movies_list = [(mid, title, image) for mid, title, image, score in similar_movies_data]
            search_movies_widgets = create_movie_grid(main_scrollable_frame, similar_movies_list,
                                                      f"Movies Similar to '{input_title}':", 1, 6)
    else:
        search_entry.delete(0, tk.END)
        search_entry.insert(0, f"No similar movies found for '{input_title}'.")
        default_frame()


def open_add_person_window(parent_window, person_roles_list, movie_id=None):
    person_window = tk.Toplevel(parent_window)
    person_window.title("Add Person")
    person_window.configure(bg="#1c1c1c")
    center_window(person_window, 300, 175)
    person_window.resizable(False, False)

    tk.Label(person_window, text="Person Name:", fg="white", bg="#1c1c1c", font=("Helvetica", 14)).grid(
        row=0, column=0, padx=10, pady=10, sticky="w"
    )
    person_name_entry = tk.Entry(person_window)
    person_name_entry.grid(row=0, column=1, padx=10, pady=5)

    tk.Label(person_window, text="Role:", fg="white", bg="#1c1c1c", font=("Helvetica", 14)).grid(
        row=1, column=0, padx=10, pady=10, sticky="w"
    )
    role_entry = tk.Entry(person_window)
    role_entry.grid(row=1, column=1, padx=10, pady=5)

    person_error_label = tk.Label(person_window, text="", fg="red", bg="#1c1c1c", font=("Helvetica", 10))
    person_error_label.grid(row=2, column=0, columnspan=2, pady=(0, 5))

    def save_person():
        person_name = person_name_entry.get().strip()
        role = role_entry.get().strip()

        if not person_name or not role:
            person_error_label.config(text="All fields are required.")
            return

        if (person_name, role) in person_roles_list:
            person_error_label.config(text="This person already has that role!")
            return

        # ✅ UPDATE MODE → save immediately
        if movie_id is not None:
            Movie.add_person_to_movie(movie_id, person_name, role)

        # ✅ Always update in-memory list
        person_roles_list.append((person_name, role))

        messagebox.showinfo("Success", f"Added '{person_name}' as '{role}'.")
        person_window.destroy()

    tk.Button(
        person_window, text="Save", fg="white", bg="green", font=("Helvetica", 10),
        command=save_person
    ).grid(row=3, column=0, columnspan=2, padx=10, pady=10)


def add_movie():
    add_movie_window = tk.Toplevel(root)
    add_movie_window.title("Add Movie")
    add_movie_window.configure(bg="#1c1c1c")
    center_window(add_movie_window, 400, 450)
    add_movie_window.resizable(False, False)

    fields = ["Title", "Overview", "Release Date", "Runtime", "Image"]
    entries = {}
    for i, field in enumerate(fields):
        tk.Label(add_movie_window, text=field + ":", fg="white", bg="#1c1c1c").grid(row=i, column=0, padx=10, pady=5)
        entry = tk.Entry(add_movie_window)
        entry.grid(row=i, column=1, padx=10, pady=5)
        entries[field] = entry

    many_to_many_fields = {
        "Genres": ("genre", "genre"),
        "Keywords": ("keyword", "keyword"),
        "Production Companies": ("production_company", "company"),
        "Production Countries": ("production_country", "country"),
        "Spoken Languages": ("spoken_language", "language"),
    }

    many_to_many_entries = {}
    index = len(fields)
    for label in many_to_many_fields.keys():
        index += 1
        tk.Label(add_movie_window, text=label + " (comma separated):", fg="white", bg="#1c1c1c").grid(row=index,
                                                                                                      column=0, padx=10,
                                                                                                      pady=5)
        entry = tk.Entry(add_movie_window)
        entry.grid(row=index, column=1, padx=10, pady=5)
        many_to_many_entries[label] = entry

    error_label = tk.Label(add_movie_window, text="", fg="red", bg="#1c1c1c", font=("Helvetica", 10))
    error_label.grid(row=index + 2, column=0, columnspan=2)

    person_roles = []

    tk.Button(
        add_movie_window, text="Add Person", fg="white", bg="grey", font=("Helvetica", 10),
        command=lambda: open_add_person_window(add_movie_window, person_roles)
    ).grid(row=14, column=0, columnspan=2, padx=10, pady=10)

    def save_movie():
        error_text = Movie.validate_movie(entries, many_to_many_entries, person_roles)
        if error_text:
            error_label.config(text=error_text)
        else:
            Movie.save_movie(entries, fields, many_to_many_entries, many_to_many_fields, person_roles)
            add_movie_window.destroy()
            messagebox.showinfo("Success", "Movie added successfully!")
            refresh_data()

    tk.Button(add_movie_window, text="Save Movie", fg="white", bg="green", font=("Helvetica", 10),
              command=save_movie).grid(row=15, column=0, columnspan=2, padx=10, pady=10)


def update_movie(movie_id):
    update_movie_window = tk.Toplevel(root)
    update_movie_window.title("Update Movie")
    update_movie_window.configure(bg="#1c1c1c")
    center_window(update_movie_window, 400, 490)
    update_movie_window.resizable(False, False)

    movie_data = Movie.get_movie_data(movie_id)

    if not movie_data:
        messagebox.showerror("Error", "Movie not found!")
        update_movie_window.destroy()
        return

    fields = ["Title", "Overview", "Release Date", "Runtime", "Image"]
    entries = {}
    for i, field in enumerate(fields):
        tk.Label(update_movie_window, text=field + ":", fg="white", bg="#1c1c1c").grid(row=i, column=0, padx=10, pady=5)
        entry = tk.Entry(update_movie_window)
        entry.insert(0, movie_data[i])
        entry.grid(row=i, column=1, padx=10, pady=5)
        entries[field] = entry

    many_to_many_fields = {
        "Genres": ("genre", "genre"),
        "Keywords": ("keyword", "keyword"),
        "Production Companies": ("production_company", "company"),
        "Production Countries": ("production_country", "country"),
        "Spoken Languages": ("spoken_language", "language"),
    }

    many_to_many_entries = {}
    for i, (label, (table, column)) in enumerate(many_to_many_fields.items(), start=len(fields)):
        tk.Label(update_movie_window, text=label + " (comma separated):", fg="white", bg="#1c1c1c").grid(row=i,
                                                                                                         column=0,
                                                                                                         padx=10,
                                                                                                         pady=5)
        entry = tk.Entry(update_movie_window)
        entry.insert(0, Movie.fetch_related_data(table, column, movie_id))
        entry.grid(row=i, column=1, padx=10, pady=5)
        many_to_many_entries[label] = entry

    error_label = tk.Label(update_movie_window, text="", fg="red", bg="#1c1c1c", font=("Helvetica", 10))
    error_label.grid(row=12, column=0, columnspan=2)

    person_roles = []

    existing_people = Movie.get_all_people(movie_id)
    for person_id, name, role in existing_people:
        person_roles.append((name, role))

    def update_people_window(chosen_movie_id):
        person_window = tk.Toplevel()
        person_window.title("Update People")
        person_window.configure(bg="#1c1c1c")
        center_window(person_window, 470, 400)
        person_window.resizable(True, True)

        people = Movie.get_all_people(chosen_movie_id)

        canvas = tk.Canvas(person_window, bg="#1c1c1c", highlightthickness=0)
        person_window_scrollbar = tk.Scrollbar(person_window, orient="vertical", command=canvas.yview)
        person_window_scrollable_frame = tk.Frame(canvas, bg="#1c1c1c")

        person_window_scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(
                scrollregion=canvas.bbox("all")
            )
        )

        canvas.create_window((0, 0), window=person_window_scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=person_window_scrollbar.set)

        canvas.bind("<Enter>", lambda e: canvas.bind_all("<MouseWheel>",
                                                         lambda e: canvas.yview_scroll(-1 * (e.delta // 120), "units")))
        canvas.bind("<Leave>", lambda e: canvas.unbind_all("<MouseWheel>"))

        canvas.pack(side="left", fill="both", expand=True)
        person_window_scrollbar.pack(side="right", fill="y")

        def save_person_changes(chosen_person_id, new_name_entry, new_role_entry):
            new_name = new_name_entry.get().strip()
            new_role = new_role_entry.get().strip()

            if not new_name or not new_role:
                messagebox.showerror("Error", "Name and person_role cannot be empty!")
                return

            duplicates = [
                (person_name.lower(), person_role.lower())
                for person_name, person_role in person_roles
            ]

            if (new_name.lower(), new_role.lower()) in duplicates:
                messagebox.showerror("Error", "This person already has this person_role!")
                return

            person_roles.append((new_name, new_role))

            Movie.save_person(chosen_person_id, chosen_movie_id, new_name, new_role)

            messagebox.showinfo("Success", f"Updated to '{new_name}' ({new_role}) successfully!")

        def delete_person(chosen_person_id, chosen_role, chosen_row_frame):
            Movie.delete_person_role(chosen_person_id, chosen_movie_id, chosen_role)

            # ✅ REMOVE FROM IN-MEMORY LIST
            person_roles[:] = [
                (person_name, person_role)
                for (person_name, person_role) in person_roles
                if not (person_role == chosen_role and person_name == name_entry.get().strip())
            ]

            messagebox.showinfo("Success", f"Deleted person_role '{chosen_role}'")
            chosen_row_frame.destroy()

        for i, (person_id, name, role) in enumerate(people):
            row_frame = tk.Frame(person_window_scrollable_frame, bg="#1c1c1c")
            row_frame.pack(fill="x", padx=10, pady=5)

            tk.Label(row_frame, text="Name:", fg="white", bg="#1c1c1c").pack(side="left")
            name_entry = tk.Entry(row_frame)
            name_entry.insert(0, name)
            name_entry.pack(side="left", padx=5)

            tk.Label(row_frame, text="Role:", fg="white", bg="#1c1c1c").pack(side="left")
            role_entry = tk.Entry(row_frame)
            role_entry.insert(0, role)
            role_entry.pack(side="left", padx=5)

            update_person_save_button = tk.Button(row_frame, text="Save", bg="green", fg="white",
                                                  command=lambda pid=person_id, ne=name_entry,
                                                                 re=role_entry: save_person_changes(pid, ne, re))
            update_person_save_button.pack(side="left", padx=5)

            delete_button = tk.Button(row_frame, text="Delete", bg="red", fg="white",
                                      command=lambda pid=person_id, r=role, rf=row_frame: delete_person(pid, r, rf))
            delete_button.pack(side="left", padx=5)

    tk.Button(
        update_movie_window, text="Add New Person", fg="white", bg="blue", font=("Helvetica", 10),
        command=lambda: open_add_person_window(update_movie_window, person_roles, movie_id)
    ).grid(row=13, column=0, columnspan=3, padx=10, pady=10)

    tk.Button(update_movie_window, text="Update People", fg="white", bg="orange", font=("Helvetica", 10),
              command=lambda: update_people_window(movie_id)).grid(row=14, column=0, columnspan=2, padx=10, pady=10)

    def save_update():
        error_text = Movie.validate_movie(entries, many_to_many_entries, person_roles)
        if error_text:
            error_label.config(text=error_text)
        else:
            Movie.save_update(movie_id, entries, fields, many_to_many_entries, many_to_many_fields, person_roles)
            update_movie_window.destroy()
            messagebox.showinfo("Success", "Movie updated successfully!")
            refresh_data()

    save_button = tk.Button(update_movie_window, text="Save Changes", fg="white", bg="green", font=("Helvetica", 10),
                            command=save_update)
    save_button.grid(row=15, column=0, columnspan=2, padx=10, pady=10)

def delete_movie(movie_id):
    if not movie_id:
        messagebox.showwarning("No movie selected", "Please select a movie to delete.")
        return

    confirm = messagebox.askyesno("Confirm Deletion", "Are you sure you want to delete this movie?")
    if confirm:
        Movie.delete_movie(movie_id)
        messagebox.showinfo("Deleted", "Movie deleted successfully.")
        refresh_data()


def toggle_password_visibility(entry, show_char="*"):
    if entry.cget('show') == '':
        entry.config(show=show_char)
    else:
        entry.config(show='')


def open_login():
    login_window = tk.Tk()
    login_window.title("Netflix User")
    login_window.configure(bg="#1c1c1c")
    center_window(login_window, 360, 290)
    login_window.resizable(False, False)

    tk.Label(login_window, text="Email:", fg="white", bg="#1c1c1c", font=("Helvetica", 14)).grid(row=0, column=0,
                                                                                                 padx=10,
                                                                                                 pady=(20, 10),
                                                                                                 sticky="w")
    email_entry = tk.Entry(login_window, font=("Helvetica", 14), width=20)
    email_entry.grid(row=0, column=1, padx=10, pady=(20, 10))

    tk.Label(login_window, text="Password:", fg="white", bg="#1c1c1c", font=("Helvetica", 14)).grid(row=1, column=0,
                                                                                                    padx=10,
                                                                                                    pady=10, sticky="w")
    password_entry = tk.Entry(login_window, show="*", font=("Helvetica", 14), width=15)
    password_entry.grid(row=1, column=1, padx=10, pady=10, sticky="w")

    toggle_btn = tk.Button(login_window, text="👁", command=lambda: toggle_password_visibility(password_entry),
                           bg="#1c1c1c", fg="white", font=("Helvetica", 12))
    toggle_btn.grid(row=1, column=1, padx=(5, 10), pady=10, sticky="e")

    def login():
        global user
        email = email_entry.get()
        password = password_entry.get()
        log = User(email, password)

        result = log.get_data("password, role, username, user_id, profile_image")

        if result and log.verify_password(result[0]):
            user = log
            user.role = result[1]
            user.username = result[2]
            user.user_id = result[3]
            user.profile_image = result[4]
            login_window.destroy()
        else:
            login_status_label.config(text="Invalid email or password!", fg="red")

    def open_register():
        register_window = tk.Toplevel(login_window)
        register_window.title("Register")
        register_window.configure(bg="#1c1c1c")
        register_window.resizable(False, False)
        center_window(register_window, 370, 290)

        tk.Label(register_window, text="Username:", fg="white", bg="#1c1c1c", font=font).grid(row=0, column=0, padx=10,
                                                                                              pady=20, sticky="w")
        new_username_entry = tk.Entry(register_window, font=font, width=20)
        new_username_entry.grid(row=0, column=1, padx=10, pady=20, sticky="w")

        tk.Label(register_window, text="Email:", fg="white", bg="#1c1c1c", font=font).grid(row=1, column=0, padx=10,
                                                                                           pady=10, sticky="w")
        new_email_entry = tk.Entry(register_window, font=font, width=20)
        new_email_entry.grid(row=1, column=1, padx=10, pady=10, sticky="w")

        tk.Label(register_window, text="Password:", fg="white", bg="#1c1c1c", font=font).grid(row=2, column=0, padx=10,
                                                                                              pady=10, sticky="w")
        new_password_entry = tk.Entry(register_window, show="*", font=font, width=15)
        new_password_entry.grid(row=2, column=1, padx=10, pady=10, sticky="w")

        reg_toggle_btn = tk.Button(register_window, text="👁",
                                   command=lambda: toggle_password_visibility(new_password_entry), bg="#1c1c1c",
                                   fg="white", font=("Helvetica", 12))
        reg_toggle_btn.grid(row=2, column=1, padx=10, pady=10, sticky="e")

        def register():
            new_username = new_username_entry.get()
            new_email = new_email_entry.get()
            new_password = new_password_entry.get()

            reg = User(new_email, new_password)

            if not new_username or not new_email or not new_password:
                register_status_label.config(text="Fields cannot be empty!", fg="red")
                return

            if not reg.is_valid_email():
                register_status_label.config(text="Invalid email format!", fg="red")
                return

            if not reg.is_valid_password():
                register_status_label.config(
                    text="Password must be 8+ chars,\nincl. uppercase, lowercase, digit, special char.",
                    fg="red"
                )
                return

            hashed_password = reg.hash_password()
            reg.password = hashed_password

            result = reg.check_email()
            if result[0] > 0:
                register_status_label.config(text="Email already exists!", fg="red")
            else:
                reg.save_user(new_username)
                register_window.destroy()

        register_status_label = tk.Label(register_window, text="", fg="white", bg="#1c1c1c", font=("Helvetica", 12))
        register_status_label.grid(row=3, column=0, columnspan=2)
        tk.Button(register_window, text="Register", command=register, bg="red", fg="white", font=font, width=15).grid(
            row=4, column=0, columnspan=2, pady=20)

    login_status_label = tk.Label(login_window, text="", fg="white", bg="#1c1c1c", font=("Helvetica", 12))
    login_status_label.grid(row=2, column=0, columnspan=2, pady=(5, 10))
    tk.Button(login_window, text="Login", command=login, bg="red", fg="white", font=("Helvetica", 14), width=20).grid(
        row=3,
        column=0,
        columnspan=2,
        pady=20)
    tk.Button(login_window, text="Register", command=open_register, bg="gray", fg="white", font=("Helvetica", 14),
              width=20).grid(
        row=4, column=0, columnspan=2)

    login_window.mainloop()


def show_user_details(previous_window=None):
    global user

    if previous_window is not None and previous_window.winfo_exists():
        previous_window.destroy()

    user_details_window = tk.Toplevel(root)
    user_details_window.title("User Details")
    user_details_window.configure(bg="#1c1c1c")
    center_window(user_details_window, 700, 550)
    user_details_window.resizable(False, False)

    main_frame = tk.Frame(user_details_window, bg="#1c1c1c")
    main_frame.grid(row=0, column=0, padx=30, pady=30, sticky="nsew")
    main_frame.grid_columnconfigure(1, weight=1)

    left_frame = tk.Frame(main_frame, bg="#1c1c1c")
    left_frame.grid(row=0, column=0, sticky="n", padx=20)

    image = Image.open(user.profile_image).resize((100, 100))
    photo = ImageTk.PhotoImage(image)

    image_label = tk.Label(left_frame, image=photo, bg="#1c1c1c")
    image_label.image = photo
    image_label.grid(row=0, column=0, pady=(0, 10))

    change_pic_btn = tk.Button(left_frame, text="Change Profile Image", command=lambda: change_profile_image(user_details_window),
                               font=("Helvetica", 10, "bold"), bg="gray", fg="white", width=18)
    change_pic_btn.grid(row=1, column=0)

    right_frame = tk.Frame(main_frame, bg="#1c1c1c")
    right_frame.grid(row=0, column=1, sticky="nw", padx=30)

    label_font = ("Helvetica", 13)
    btn_font = ("Helvetica", 10, "bold")

    def create_info_row(label_text, value, row, property):
        tk.Label(right_frame, text=f"{label_text}:", fg="white", bg="#1c1c1c", font=label_font).grid(row=row, column=0,
                                                                                                     sticky="w", pady=5)
        tk.Label(right_frame, text=value, fg="white", bg="#1c1c1c", font=label_font).grid(row=row, column=1, sticky="w",
                                                                                          pady=5, padx=(10, 20))
        tk.Button(right_frame, text=f"Change {label_text.lower()}", command=lambda w=user_details_window, p=property: change_property(p, w),
                  font=btn_font, bg="gray",
                  fg="white", width=18).grid(row=row, column=2, pady=5)

    create_info_row("Username", user.username, 0, "username")
    create_info_row("Email", user.email, 1, "email")
    create_info_row("Password", "*" * 8, 2, "password")

    favorites_label = tk.Label(user_details_window, text="Favorite Movies:", font=("Helvetica", 16, "bold"), fg="white",
                               bg="#1c1c1c")
    favorites_label.grid(row=1, column=0, sticky="w", padx=30, pady=(20, 10))

    canvas = tk.Canvas(user_details_window, bg="#1c1c1c", highlightthickness=0)
    canvas.grid(row=2, column=0, sticky="nsew")

    scrollbar = tk.Scrollbar(user_details_window, orient="vertical", command=canvas.yview)
    scrollbar.grid(row=2, column=1, sticky="ns", pady=(0, 10), padx=(0, 30))

    scrollable_frame = tk.Frame(canvas, bg="#1c1c1c")
    scrollable_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))

    canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
    canvas.configure(yscrollcommand=scrollbar.set)
    canvas.bind("<Enter>", lambda e: canvas.bind_all("<MouseWheel>",
                                                     lambda e: canvas.yview_scroll(-1 * (e.delta // 120), "units")))
    canvas.bind("<Leave>", lambda e: canvas.unbind_all("<MouseWheel>"))

    favorite_movies = Movie.get_favourites_data(user.user_id)

    if favorite_movies:
        create_movie_grid(scrollable_frame, favorite_movies, "", 0, 3)
    else:
        tk.Label(scrollable_frame, text="No favorite movies.", fg="white", bg="#1c1c1c", font=("Helvetica", 12)).grid(
            row=0, column=0, padx=20, pady=20)


def center_window(win, width, height):
    screen_width = win.winfo_screenwidth()
    screen_height = win.winfo_screenheight()
    x = (screen_width // 2) - (width // 2)
    y = (screen_height // 2) - (height // 2)
    win.geometry(f"{width}x{height}+{x}-{y}")


def clear_widgets(widget_list):
    for widget in widget_list:
        widget.destroy()

def refresh_profile_image():
    global profile_button, user
    if user.role != 'user':
        return

    profile_icon = Image.open(user.profile_image).resize((40, 40))
    profile_photo = ImageTk.PhotoImage(profile_icon)
    profile_button.config(image=profile_photo)
    profile_button.image = profile_photo


def refresh_data():
    if not search_entry.get().strip():
        default_frame()
    refresh_profile_image()


def default_frame():
    global popular_movies_widgets, recent_movies_widgets, recommended_movies_widgets, search_movies_widgets

    for widget in popular_movies_widgets + recent_movies_widgets + recommended_movies_widgets + search_movies_widgets:
        widget.destroy()

    popular_movies_widgets.clear()
    recent_movies_widgets.clear()
    recommended_movies_widgets.clear()
    search_movies_widgets.clear()

    row = 2

    favourite_movies = Movie.get_favourites_ids(user.user_id)
    if favourite_movies:
        recommended = Movie.get_recommended_movies(user.user_id)
        if recommended:
            recommended_movies_widgets = create_movie_grid(main_scrollable_frame, recommended, "Recommended for You:",
                                                           row,
                                                           6)
            row += 2

    popular_movies = Movie.fetch_movies("popularity")
    if popular_movies:
        popular_movies_widgets = create_movie_grid(main_scrollable_frame, popular_movies, "Most Popular Movies:", row,
                                                   6)
        row += 2

    recent_movies = Movie.fetch_movies("release_date")
    if recent_movies:
        recent_movies_widgets = create_movie_grid(main_scrollable_frame, recent_movies, "Most Recent Movies:", row, 6)


user = None
profile_button = None

recommended_movies_widgets = []
popular_movies_widgets = []
recent_movies_widgets = []
search_movies_widgets = []

open_login()

if user:
    root = tk.Tk()
    root.title("NETFLIX")
    root.configure(bg="#1c1c1c")
    main_screen_width = root.winfo_screenwidth()
    main_screen_height = root.winfo_screenheight()
    center_window(root, main_screen_width - 75, main_screen_height - 50)
    root.resizable(False, False)

    main_row = 2

    main_canvas = tk.Canvas(root, bg="#1c1c1c", highlightthickness=0)

    main_scrollbar = tk.Scrollbar(root, orient="vertical", command=main_canvas.yview)
    main_scrollable_frame = tk.Frame(main_canvas, bg="#1c1c1c")
    main_scrollable_frame.bind("<Configure>", lambda e: main_canvas.configure(scrollregion=main_canvas.bbox("all")))

    main_canvas.create_window((0, 0), window=main_scrollable_frame, anchor="nw")
    main_canvas.configure(yscrollcommand=main_scrollbar.set)

    netflix_logo = Image.open("netflix-logo.png").resize((200, 60))
    netflix_photo = ImageTk.PhotoImage(netflix_logo)

    logo_label = tk.Label(main_scrollable_frame, image=netflix_photo, bg="#1c1c1c")
    logo_label.image = netflix_photo
    logo_label.grid(row=0, column=0, padx=30, pady=10, sticky="w")

    welcome_label = tk.Label(main_scrollable_frame, text=f"Welcome, {user.username}", fg="white", bg="#1c1c1c",
                             font=("Helvetica", 16))
    welcome_label.grid(row=0, column=0, columnspan=3, padx=10, sticky="e")

    refresh_button = tk.Button(main_scrollable_frame, text="Refresh", command=refresh_data, bg="gray", fg="white")
    refresh_button.grid(row=0, column=4, padx=20, sticky="w")

    search_entry = tk.Entry(main_scrollable_frame, width=40, bg="#333", fg="white", insertbackground="white")
    search_entry.grid(row=0, column=4, sticky="e")

    search_button = tk.Button(main_scrollable_frame, text="Search", command=search_movies, bg="red", fg="white")
    search_button.grid(row=0, column=5, padx=5, sticky="w")

    if user.role == 'administrator':
        add_button = tk.Button(main_scrollable_frame, text="Add Movie", bg="blue", fg="white", font="Helvetica",
                               width=12,
                               command=add_movie)
        add_button.grid(row=0, column=5, padx=10, pady=10, sticky="e")
    else:
        profile_icon = Image.open(user.profile_image).resize((40, 40))
        profile_photo = ImageTk.PhotoImage(profile_icon)
        profile_button = tk.Button(main_scrollable_frame, image=profile_photo, bg="#1c1c1c", activebackground="#333",
                                   command=show_user_details)
        profile_button.image = profile_photo
        profile_button.grid(row=0, column=5, padx=30, pady=5, sticky="e")

    main_canvas.bind("<Enter>", lambda e: main_canvas.bind_all("<MouseWheel>",
                                                               lambda e: main_canvas.yview_scroll(-1 * (e.delta // 120),
                                                                                                  "units")))
    main_canvas.bind("<Leave>", lambda e: main_canvas.unbind_all("<MouseWheel>"))
    default_frame()

    main_canvas.pack(side="left", fill="both", expand=True)
    main_scrollbar.pack(side="right", fill="y")

    root.mainloop()
