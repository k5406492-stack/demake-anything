"""Every word in the game. What people say has as many lines as in the original, because the rules count them. Lines that spoke of the web, of
clicking or of BrowserQuest are written anew, and so is all that the bard and the wizard in the wood say: the original had other people's songs there."""
SAYS = dict(
    guard=["Hello there", "We don't need to see your identification", "You are not the player we're looking for", "Move along, move along..."],
    king=["Hi, I'm the King", "I run this place", "Like a boss", "I talk to people", "Like a boss", "I wear a crown", "Like a boss", "I do nothing all day", "Like a boss", "Now leave me alone", "Like a boss"],
    octocat=["Welcome to Saltwick!", "It is a demake of BrowserQuest, which was played in web browsers.", "Little Workshop and Mozilla made that, and gave its source code away."],
    villagegirl=["Hi there, adventurer!", "How do you like this game?", "It all fits on a single cartridge! Isn't it crazy?", "It used to take a server and a web page.", "I don't know much about it, after all I'm just a program.",
                 "If I ever forget my lines, blow on the contacts."],
    villager=["Howdy stranger. Do you like poetry?", "Roses are red, violets are blue...", "I like hunting rats, and so do you...", "The rats are dead, now what to do?", "To be honest, I have no clue.", "Maybe the forest, could interest you...",
              "or instead, cook a rat stew."],
    priest=["Oh, hello, young friend.", "Wisdom is everything, so I'll share a few guidelines with you.", "You are free to go wherever you like in this world", "but beware of the many foes that await you.",
            "You can find many weapons and armors by killing enemies.", "The tougher the enemy, the higher the potential rewards.", "You can also unlock achievements by exploring and hunting.", "Press START to see a list of all the achievements.",
            "Please stay a while and enjoy the many surprises of Saltwick", "Farewell, young friend."],
    scientist=["Greetings.", "I am the inventor of these two potions.", "The red one will replenish your health points...", "The orange one will set you on fire and make you invincible...", "But it only lasts for a short while.", "So make good use of it!",
               "Now if you'll excuse me, I need to get back to my experiments..."],
    agent=["Do not try to bend the sword", "That's impossible", "Instead, only try to realize the truth...", "There is no sword."],
    sorcerer=["Ah... I had foreseen you would come to see me.", "Well? How do you like my new staff?", "Pretty cool, eh?", "Where did I get it, you ask?", "I understand. It's easy to get envious.", "I actually crafted it myself, using my mad wizard skills.",
              "But let me tell you one thing...", "There are lots of items in this game.", "Some more powerful than others.", "In order to find them, exploration is key.", "Good luck."],
    beachnpc=["Don't mind me, I'm just here on vacation.", "I have to say...", "These giant crabs are somewhat annoying.", "Could you please get rid of them for me?"],
    coder=["Hi! Do you know that you could once play this on a tablet or a phone?", "That's the beauty of open source!", "Give that one a try too..."],
    desertnpc=["Nobody just strolls into these mountains...", "An ancient undead lord is said to dwell here.", "Nobody knows exactly what he looks like...", "...for none has lived to tell the tale.", "It's not too late to turn around and go home, kid."],
    singer=["Oh, a visitor! Sit down, sit down.", "I am a bard. I sing for the bats down here.", "They are a difficult audience.", "Would you like to hear my latest?", "Ahem.", "A crab went up the hill one day...", "...and found the hill was far away...", "...so back it went into the bay.",
            "It has forty more verses.", "They are all about the crab.", "You are backing away. The bats do that too.", "Come again! I practise every day."],
    flyer=["Shh. I am listening to the trees.", "This one says it is a tree.", "That one says the same.", "Wise, aren't they?"])
# the line at the bottom, in the order of N_... in rules/rules.h
NOTES = ["Welcome to Saltwick!", "Welcome back to Saltwick!", *("You killed " + k for k in ("a rat", "a skeleton", "a goblin", "an ogre", "a spectre", "a crab", "a bat", "an evil eye", "a snake", "a greater skeleton", "the skeleton king", "a death knight")),
         "You pick up a steel sword", "You pick up an axe", "You pick up a morning star", "You pick up a magic sword", "You pick up a blazing sword", "You wield the ultimate sword", *(f"You equip a {k} armor" for k in ("leather", "mail", "plate", "ruby", "golden")), "You drink a health potion",
         "You eat a burger", "You eat a cake", "You feel the power of fire!", "You already have this", "You already have this", "You wield a better weapon", "You wear a better armor"]
# the number of each achievement, its name and what it takes
WON = {1: ("A True Warrior", "Find a new weapon"), 2: ("Into the Wild", "Venture outside the village"), 3: ("Angry Rats", "Kill 10 rats"), 4: ("Small Talk", "Talk to a non-player character"), 5: ("Fat Loot", "Get a new armor set"),
       6: ("Underground", "Explore at least one cave"), 7: ("At World's End", "Reach the south shore"), 8: ("Coward", "Successfully escape an enemy"), 9: ("Among the Graves", "Find the graveyard"), 10: ("Skull Collector", "Kill 10 skeletons"),
       12: ("No Man's Land", "Travel through the desert"), 13: ("Hunter", "Kill 50 enemies"), 14: ("Still Alive", "Revive your character five times"), 15: ("Meatshield", "Take 5,000 points of damage"), 16: ("Hot Spot", "Enter the volcanic mountains"),
       17: ("Hero", "Defeat the final boss"), 18: ("On Fire", "Drink the fire potion"), 19: ("For Science", "Eat the cake"), 20: ("Patient Listener", "Hear the bard in his cave")}
ONCE = dict(achievement="Achievement unlocked!", start="PRESS START", credit="After BrowserQuest by Little Workshop and Mozilla", dead="You are dead", again="Press START to try again", pause="PAUSE", achievements="ACHIEVEMENTS", more="LEFT AND RIGHT TURN THE PAGE")
