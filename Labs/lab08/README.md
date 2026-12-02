# Lab 08: GitHub Process and Valgrind

## Goal

The goal of this lab is to practice following the GitHub Flow process described in class to fix memory leaks in a particle simulation application.

## What You Will Learn

1. How to run Valgrind to determine memory leaks in an applicaiton.
2. Practice debugging and fixing issues (segmentation faults / memory leaks) in an existing application.
3. How to follow good memory management C++ practices.
4. Practice following the GitHub Flow process with other students in your lab.
5. How to create branches, submit pull requests, review code, and merge changes into a GitHub repository.

## What's in lab08

- `Makefile`: Used for building Lab 08.
- `main.cpp`: The program that runs the simultion and displays on the screen.
- `Particle.h`: A basic struct for a particle.
- `ParticleSystem.h` and `ParticleSystem.cpp`: A physics based particle simulator.
- `Force.h`: Forces that can be added to the particle simulation.
- `Obstacle.h` and `Obstacle.cpp`: Simple obstacles that can be added to the particle simulator for interaction.

# Overview

### 1. General

This particle simulator uses the `ncurses` library to create an interactive particle simulation on the command line.  Users can press keyboard keys (any character execpt numbers 1-9) to create particles and obstacles (keys 1-9).  Particles and obstacles will be placed at the location of the mouse.

The particle simulator has several memory leaks and bugs that you and 1 or 2 other lab members will fix through the GitHub Flow process.

### 2. Dependencies

This program relies on the `ncurses` library.  This is already installed on the lab machines, but you may install this library by following directions for your specfic environment.

### 3. Build and run

The following commands will build and run your particle simulation on the lab machines (SSH will work as well):
```
cd lab08
make
./build/particles
```

### 4. The Particle Application

Once you have the program running execute the following.  **To exit the program type "q".**

**Create Particles:**

* Press a key on the keyboard (any character except 1-9).
* You should see 20 particles appear wherever your mouse is located as the character typed.
* Repeat as many times as you like.

**Create Obstacles:**

* Press a number key on the keyboard (numbers 1-9).
* You see an obstacle appear wherever your mouse is located.  The size of the obstacle depends on the number typed.
* Repeat as many times as you like.
* Particles should bounce off the obstacles.
* Enjoy and feel free to modify the physics!

### 5. Lab 08 - Expected Workflow

The expected workflow for this lab is:

* **Milestone 1** - Execute Valgrind and see memory leaks.
* **Milestone 2** - Practice the GitHub Flow process.
* **Milestone 3** - Fix the Memory Leaks.

Run all commands from the cloned `lab08` directory unless a step says otherwise.

## Milestone 1 - Execute Valgrind and see memory leaks

Milestone 1 involves running Valgrind and confirming that there are indeed memory leaks in the particle simulation.  This will be the starting point for knowing what problems to fix, how to potentially fix them, and how to verify they are fixed.

#### Using Valgrind to detect memory leaks

If you're familiar with Java, you know that the jvm handles recycling the memory dynamically allocated in the heap. However, in C/C++ the memory is not recycled automatically, meaning your program is prone to memory leakage where your programs can run out memory. All the memory that is allocated dynamically must be recycled using  [`free(void*)`](http://www.cplusplus.com/reference/cstdlib/free/) which should be used when using `malloc`,`calloc` which are used in the C programming language memory calls. Since we are programming in C++ these should not be used in this class.

In C++, the `new` operator is used to dynamically allocate memory. When using the `new` operator you need to use `delete ptrName`. Click [`here`](https://www.geeksforgeeks.org/g-fact-30/) for more information. When dynamically allocating an array using `new [] ` you need to use `delete [] ptrName`. Click [`here`](http://www.cplusplus.com/reference/new/operator%20delete[]/) for more information. **Note: `delete/delete[]` are specific to C++ while `free` works on both C/C++.**  

With this information, you might be thinking, how can I detect possible memory leaks?  

This is where using `Valgrind` is helpful in detecting memory leaks. Click [here](https://valgrind.org/docs/manual/quick-start.html) to reference the manual. The Valgrind tool suite provides a number of debugging and profiling tools that help you make your programs faster and more correct. The most popular of these tools is called **Memcheck**. Memcheck helps you by identifying possible memory-related issues in your C/C++ programs.

#### To run Valgrind on your program follow the steps below:

  * Make sure valgrind is installed in your system (valgrind is by default installed on CSE machines and the docker environment) by typing `valgrind` in your command prompt. If you're using your own linux machine, on command prompt run `sudo apt install valgrind`.
  
  * Make sure you compile your code in debugging mode, just like the steps above in running gdb.
  
  * Then, assuming your program `program` needs two arguments `arg1 arg2`to run on the command prompt (e.g. `./program arg1 arg2`), simply run `valgrind --leak-check=yes ./program arg1 arg2`

    After running valgrind, and exiting your particle program, you should see output similar to below:

    ````
    % valgrind --leak-check=yes ./build/particles 
      ==146628== Memcheck, a memory error detector
      ==146628== Copyright (C) 2002-2022, and GNU GPL'd, by Julian Seward et al.
      ==146628== Using Valgrind-3.22.0 and LibVEX; rerun with -h for copyright info
      ==146628== Command: ./build/particles
      ==146628== 
      ==146628== 
      ==146628== HEAP SUMMARY:
      ==146628==     in use at exit: 70,803 bytes in 367 blocks
      ==146628==   total heap usage: 385 allocs, 18 frees, 158,955 bytes allocated
      ==146628== 
      ==146628== 9 bytes in 1 blocks are possibly lost in loss record 8 of 92
      ==146628==    at 0x4846828: malloc (in /usr/libexec/valgrind/vgpreload_memcheck-amd64-linux.so)
      ==146628==    by 0x4D1A37E: strdup (strdup.c:42)
      ==146628==    by 0x48AF6A5: ??? (in /usr/lib/x86_64-linux-gnu/libtinfo.so.6.4)
      ==146628==    by 0x48B4278: _nc_tiparm (in /usr/lib/x86_64-linux-gnu/libtinfo.so.6.4)
      ==146628==    by 0x4881B53: newterm_sp (in /usr/lib/x86_64-linux-gnu/libncurses.so.6.4)
      ==146628==    by 0x48824D4: newterm (in /usr/lib/x86_64-linux-gnu/libncurses.so.6.4)
      ==146628==    by 0x4882567: initscr (in /usr/lib/x86_64-linux-gnu/libncurses.so.6.4)
      ==146628==    by 0x10A731: main (main.cpp:32)
      ==146628== 
      ==146628== 16 bytes in 1 blocks are definitely lost in loss record 13 of 92
      ==146628==    at 0x4846FA3: operator new(unsigned long) (in /usr/libexec/valgrind/vgpreload_memcheck-amd64-linux.so)
      ==146628==    by 0x10A830: main (main.cpp:56)
      ==146628== 
      ...
      ...
      ...
      ==146628== 
      ==146628== 2,880 bytes in 1 blocks are definitely lost in loss record 86 of 92
      ==146628==    at 0x48485C3: operator new[](unsigned long) (in /usr/libexec/valgrind/vgpreload_memcheck-amd64-linux.so)
      ==146628==    by 0x10B1CB: ParticleSystem::addParticles(int, float, float, char) (ParticleSystem.cpp:8)
      ==146628==    by 0x10AA38: main (main.cpp:84)
      ==146628== 
      ==146628== LEAK SUMMARY:
      ==146628==    definitely lost: 2,896 bytes in 2 blocks
      ==146628==    indirectly lost: 0 bytes in 0 blocks
      ==146628==      possibly lost: 712 bytes in 9 blocks
      ==146628==    still reachable: 67,195 bytes in 356 blocks
      ==146628==         suppressed: 0 bytes in 0 blocks
      ==146628== Reachable blocks (those to which a pointer was found) are not shown.
      ==146628== To see them, rerun with: --leak-check=full --show-leak-kinds=all
      ==146628== 
      ==146628== For lists of detected and suppressed errors, rerun with: -s
      ==146628== ERROR SUMMARY: 17 errors from 13 contexts (suppressed: 0 from 0)

    ````

    The task for this lab is to delete all the dynamically allocated memory using the **appropriate** deallocation methods. Here's a [link](http://cs.ecs.baylor.edu/~donahoo/tools/valgrind/messages.html) that talks about some common error messages on Valgrind Memcheck.

    After you have fixed all the memory leak issues, you should see a message similar to below:

    ````
        ==1661== 
    ==1661== HEAP SUMMARY:
    ==1661==     in use at exit: 0 bytes in 0 blocks
    ==1661==   total heap usage: 16 allocs, 16 frees, 74,280 bytes allocated
    ==1661== 
    ==1661== All heap blocks were freed -- no leaks are possible
    ==1661== 
    ````

---

For **Milestone 1** verify that the particle simulation runs as described and that Valgrind reports that there are memory leaks.  These are the problems that we will need to fix as a team in the following Milestones.

---


## Milestone 2 - Practice the GitHub Flow process

This portion of the assignment should be completed in groups of 2 or 3 lab members.  You should all join the same Lab 08 assignment through the provided Classroom 50 link.  There is at least one memory leak involving each of the following classes:

* `Force`
* `Obstacle`
* `ParticleSystem`

For example, observe that in `main.cpp`, the `Gravity` force is added to the particle system.  When it is added, `new` is called, however, the corresponding `delete` method is not.  This is the memory leak described above in the Valgrind output here:

```
      ...
      ==146628== 16 bytes in 1 blocks are definitely lost in loss record 13 of 92
      ==146628==    at 0x4846FA3: operator new(unsigned long) (in /usr/libexec/valgrind/vgpreload_memcheck-amd64-linux.so)
      ==146628==    by 0x10A830: main (main.cpp:56)
      ...
```

### The GitHub Flow Process

As a group of 2 or 3 lab members, we are going to use the [GitHub](https://docs.github.com/en/get-started/using-github/github-flow) Flow process to fix these issues, which is described below:

1. **Log an Issue**
2. **Assign the Issue**
3. **Create a Branch**
4. **Make Changes**
5. **Create a Pull Request**
6. **Address Review Comments**
7. **Merge the Pull Request**
8. **Delete the Branch**

### Practice: GitHub Flow

Let's follow this process to fix the `Gravity` bug.  **Note:** You should work together **on one machine** to accomplish this task.

#### 1. Log an Issue

Create an issue on the GitHub repository for Lab 08 for fixing the `Gravity` memory leak.  Let's name the branch `Fix Gravity memory leak`.  Give the issue a description based on the details above, including the three lines of Valgrind output above.  This way you developers know how to reproduce and how to validate when the memory leak is fixed.

#### 2. Assign the Issue

Assign the issue to one of your lab members (it could be yourself).

#### 3. Create a Branch

On one machine, create a branch from `main` to fix the issue.  The following command creates a branch and checks it out:

```
git checkout -b bug/gravity_memory_leak
```

You can see that you are now in a different branch with the following commands:

```
# See the branches - it should show that you are in the **bug/gravity_memory_leak**
git branch

# See the current file status - everything should be Unmodified
git status

# See the git log - It should show your current commit and your branch pointing to that commit.
git log
```

As a group, you will make changes and fix the issue on this branch.

#### 4. Make Changes

Now that you are in a separate branch, you should fix the issue together on your local repository.

* __Hint:__ In the `ParticleSystem` class, you have a list of forces:

```
  Force* forces[MAX_FORCES];
  int numParticles;
```

You will need to delete each force when the ParticleSystem is deleted (e.g. in the destructor).  After fixing the issue, run valgrind again to check if the error is fixed:

```
valgrind --leak-check=yes ./build/particles 
```

It is likely that there will still be other errors related to memory leaks as this is just one of them.

#### 5. Create a Pull Request

After making these changes, we will need to commit, push to GitHub, and create a pull request.  Let's start by seeing the status:

```
% git status
On branch bug/gravity_memory_leak

Changes not staged for commit:
  (use "git add <file>..." to update what will be committed)
  (use "git restore <file>..." to discard changes in working directory)
        modified:   ParticleSystem.cpp
        modified:   ParticleSystem.h
```

The **modified** state means that there are changes in these files that need to be **staged** (or combined into one atomic commit) before they can be committed.  Let's stage the files through the `git add <file>` command.  You can add each file individually, or add all files with `git add .`.  Run the following to see that the files have been staged.

```
% git add .
% git status
On branch bug/gravity_memory_leak

Changes to be committed:
  (use "git restore --staged <file>..." to unstage)
        modified:   ParticleSystem.cpp
        modified:   ParticleSystem.h
```

Notice that these files have been staged and are ready for commit.  Let's commit the change:

```
% git commit -m "Fixed memory leak by deleting forces in the particle system."
```

Now we are ready to push to GitHub:

```
# git push <remote> <branch>
git push origin bug/gravity_memory_leak
```

Navigate to GitHub and verify that the branch exists.  Now we will create a pull request.

* Navigate to your `bug/gravity_memory_leak` branch and click "Contribute -> Open Pull Request".
* Create a title and description.
* In the description [link the pull request](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/linking-a-pull-request-to-an-issue) to the issue you opened earlier by writing `fixes #1` (assuming the issue you logged was issue number 1).
* Open the pull request.
* Assign to the other group members as the reviewers.  (GitHub allows you to enforce reviews on pull requests.  See how to configure [protected branches](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches#require-pull-request-reviews-before-merging) for more details.)

#### 6. Address Review Comments

The reviewer should now look at the changes in the the pull request.  There are two options:

  * __Suggest Changes__ - Reviewers can and should suggest changes in a pull request.  This is where most interaction takes place in the modern workflow.  It also enables mentorship and high-quality code.  It is good to suggest changes here.
  * __Approve Pull Request__ - If everything looks good, the approver(s) can approve the pull request and mark it as ready to be merged.

#### 7. Merge the Pull Request

Merge the pull request!  This will push your changes into the main branch.  Now we need to updata our local main branch and prepare for the next fix.  On your local system you can get the latest:

```
# Go back to the main branch
git checkout main

# Pull in the latest changes
git pull origin main

# Notice that you have the latest history
git log
```

Congradualations!  You are now ready to start working on your next issue.

#### 8. Delete the Branch

Just like cleaning up memory leaks, it is easy to create pointers to branches that have been merged.  These branches are usually not necessary as the commits already exist in the main history.  The last step in the GitHub Flow process is to delete your branches.  You can do that with the following lines of code:

```
# Delete the branch locally
git branch -D bug/gravity_memory_leak

# Delete the branch on the remote
git push origin :bug/gravity_memory_leak
```

The second command means `git push <remote> <local branch to push>:<branch on the remote>`.  When the local branch is blank, it means to push nothing to the remote branch or delete the remote branch.  You can also delete the remote branch using GitHub.

---

For **Milestone 2** you should have fixed the gravity memory link in your main branch and the following are true:

- [ ] The gravity memory leak should be fixed.
- [ ] You should have one closed issue related to the gravity memory leak assigned to developer A.
- [ ] You should have a closed linked pull request to the issue assigned to developer A.
- [ ] The pull request should be reviewed and approved by developer B.
- [ ] The `bug/gravity_memory_leak` branch should be deleted on the GitHub repository.

---


## Milestone 3 - Fix the Memory Leaks

Milestone 3 involves fixing the remaining memory leaks in the program.  To do this we will devide up the work between other members using the GitHub Flow process.  Create issues for the remaining memory leaks (e.g. other items in the `ParticleSystem` class, the `Obstacle` class, and the `main.cpp`).  There are several issues you will need to fix.  Here is a todo list:

1. Create issues for items that need fixed.
2. Assign those issues to separate developers.
3. Each developer follows the GitHub Flow process to create pull requests.
4. Assign reviewers to the pull requests.
5. Merge in the changes.

You will be finished with this lab when there are no memory leaks or segmentation faults. 

**Hints:** When fixing issues, consider the following common memory errors:

  - **new / delete** - Remember anytime we add an object to the heap with _new_ we must also _delete_ it.  Also, be sure to use the correct forms of new and delete.  For example if you create an array with _new_ be sure to use _delete[]_ when you delete it.
  - **Big 3** - If you have a class that stores dynamically allocated data, be sure to implement the Big 3 methods:
    - **Destructor** - Delete any dynamically allocated memory in a class to avoid memory leaks.
    - **Copy Constructor** - Be sure a deep copy of dynamically allocated memory is made rather than a shallow copy.  Alternatively, you can delete the copy constructor (as in the ParticleSystem class) so that it cannot be copied.
    - **Assignment Operator** - This is the same as the copy constructor.
  - **Ownership** - Unfortunately C++ does not have a clear picture of what object owns the pointer.  This decision will need to be made by the programmer, but somewhere in the program, a class or method needs to delete dynamically allocated memory.
  - **Unique Pointers** - If you are using dynamic memory, it's often a good idea to use a `std::unique_ptr<type>` instead of _new_ and _delete_ if possible.  This way, the pointer will be deleted by the unique_ptr and there will not be a memory leak.ownership of the pointer wherever it is provided, however, we will discuss this later in the course.
  - **Passing by Reference vs Value** - Consider passing by reference to functions rather than by value for classes that contain dynamic memory, especially arrays, as this memory will need to by copied using the copy constructor or assignment operator.
  - **Deleting Multiple Times** - It is possible that you may fix one memory error, but it can cause another segmentation fault.  For example, you may try to fix a memory leak by calling delete, however, elsewhere in the code might try to delete the same memory location again.  You may need to use `gdb` to help solve these errors.

  **Note: You may fix these errors however you want.**

---

For **Milestone 3** you should have a working particle simulation with no memory leaks.  You should also have a well documented GitHub repository with closed issues and pull requests.  Here are the criteria:

- [ ] Particle Simulation works
- [ ] Valgrind existed without memory leaks:
    ````
        ==1661== 
    ==1661== HEAP SUMMARY:
    ==1661==     in use at exit: 0 bytes in 0 blocks
    ==1661==   total heap usage: 16 allocs, 16 frees, 74,280 bytes allocated
    ==1661== 
    ==1661== All heap blocks were freed -- no leaks are possible
    ==1661== 
    ````
- [ ] On GitHub you have several closed issues (at least one assigned to you other than the gravity memory leak)
- [ ] These issues are tied to pull requests that have been reviewed.  You should have reviewed at least one pull request.
- [ ] There should be no memory leak branches left on the GitHub repository.
---
