"""
Seed data management command for SmartTour.
Populates destinations, attractions, hotels, restaurants, and transportation.
Run: python manage.py seed_data
"""

from django.core.management.base import BaseCommand
from django.db import transaction
from smarttour_app.models import (
    Destination,
    TouristPlace,
    Hotel,
    Restaurant,
    Transportation,
)


class Command(BaseCommand):
    help = 'Seed the database with sample tourism data for SmartTour'

    def handle(self, *args, **options):
        with transaction.atomic():
            self.stdout.write(self.style.SUCCESS('Starting seed data...'))

            # Clear existing data
            TouristPlace.objects.all().delete()
            Hotel.objects.all().delete()
            Restaurant.objects.all().delete()
            Transportation.objects.all().delete()
            Destination.objects.all().delete()

            destinations = self._seed_destinations()
            self._seed_places(destinations)
            self._seed_hotels(destinations)
            self._seed_restaurants(destinations)
            self._seed_transportation(destinations)

            self.stdout.write(self.style.SUCCESS(f'Seed complete!'))
            self.stdout.write(f'  Destinations: {Destination.objects.count()}')
            self.stdout.write(f'  Attractions: {TouristPlace.objects.count()}')
            self.stdout.write(f'  Hotels: {Hotel.objects.count()}')
            self.stdout.write(f'  Restaurants: {Restaurant.objects.count()}')
            self.stdout.write(f'  Transportation: {Transportation.objects.count()}')

    def _seed_destinations(self):
        self.stdout.write('  Seeding destinations...')
        dests_data = [
            {
                'name': 'Goa', 'state': 'Goa', 'rating': 4.5,
                'description': "Goa is India's smallest state by area and the fourth smallest by population. Known for its pristine beaches, Portuguese architecture, vibrant nightlife, and seafood cuisine, Goa is a top tourist destination. The state offers a unique blend of Indian and Portuguese cultures, with beautiful churches, temples, and forts dotting the coastline.",
                'best_time': 'November to February', 'approximate_budget': 15000,
                'latitude': 15.2993, 'longitude': 74.1240, 'popularity': 95, 'is_featured': True,
            },
            {
                'name': 'Jaipur', 'state': 'Rajasthan', 'rating': 4.6,
                'description': "Jaipur, the Pink City, is the capital of Rajasthan and a UNESCO World Heritage Site. Famous for its magnificent palaces, forts, and vibrant bazaars, Jaipur showcases Rajput architecture at its finest. Key attractions include Amber Fort, City Palace, Hawa Mahal, and Jantar Mantar.",
                'best_time': 'October to March', 'approximate_budget': 12000,
                'latitude': 26.9124, 'longitude': 75.7873, 'popularity': 90, 'is_featured': True,
            },
            {
                'name': 'Manali', 'state': 'Himachal Pradesh', 'rating': 4.7,
                'description': "Manali is a high-altitude Himalayan resort town in Himachal Pradesh. Surrounded by towering peaks and lush pine forests, it's a popular destination for trekking, skiing, and adventure sports. The town offers breathtaking views of snow-capped mountains, meandering rivers, and ancient temples.",
                'best_time': 'March to June, October to February', 'approximate_budget': 18000,
                'latitude': 32.2396, 'longitude': 77.1887, 'popularity': 88, 'is_featured': True,
            },
            {
                'name': 'Kerala', 'state': 'Kerala', 'rating': 4.8,
                'description': "Kerala, God's Own Country, is known for its palm-lined beaches, backwaters, and network of canals. The Western Ghats provide a stunning backdrop with tea gardens, spice plantations, and wildlife sanctuaries. Alleppey's houseboats, Munnar's tea hills, and Kochi's colonial architecture are highlights.",
                'best_time': 'September to March', 'approximate_budget': 20000,
                'latitude': 10.8505, 'longitude': 76.2711, 'popularity': 92, 'is_featured': True,
            },
            {
                'name': 'Agra', 'state': 'Uttar Pradesh', 'rating': 4.5,
                'description': "Agra is home to the iconic Taj Mahal, one of the Seven Wonders of the World. The city showcases Mughal architecture with monuments like Agra Fort, Fatehpur Sikri, and Itmad-ud-Daulah's Tomb. Agra's rich history, crafts, and Mughlai cuisine make it a must-visit destination.",
                'best_time': 'November to February', 'approximate_budget': 10000,
                'latitude': 27.1767, 'longitude': 78.0081, 'popularity': 85, 'is_featured': True,
            },
            {
                'name': 'Darjeeling', 'state': 'West Bengal', 'rating': 4.6,
                'description': "Darjeeling is a charming hill station in the Lesser Himalayas, famous for its tea plantations and stunning views of Kanchenjunga. The Darjeeling Himalayan Railway (Toy Train) is a UNESCO World Heritage Site. The town offers Buddhist monasteries, colonial architecture, and nature trails.",
                'best_time': 'March to May, October to November', 'approximate_budget': 16000,
                'latitude': 27.0360, 'longitude': 88.2627, 'popularity': 80, 'is_featured': True,
            },
            {
                'name': 'Rishikesh', 'state': 'Uttarakhand', 'rating': 4.5,
                'description': "Rishikesh, the Yoga Capital of the World, sits on the banks of the Ganges at the foothills of the Himalayas. Known for ashrams, yoga centers, and adventure sports like river rafting and bungee jumping. The Laxman Jhula and Triveni Ghat are iconic landmarks.",
                'best_time': 'September to April', 'approximate_budget': 11000,
                'latitude': 30.0869, 'longitude': 78.2676, 'popularity': 78, 'is_featured': False,
            },
            {
                'name': 'Udaipur', 'state': 'Rajasthan', 'rating': 4.7,
                'description': "Udaipur, the City of Lakes, is one of India's most romantic destinations. Surrounded by the Aravalli Hills, it features shimmering lakes, marble palaces, and rooftop restaurants. The City Palace, Lake Pichola, and Jagdish Temple are architectural marvels.",
                'best_time': 'October to March', 'approximate_budget': 14000,
                'latitude': 24.5854, 'longitude': 73.7125, 'popularity': 82, 'is_featured': False,
            },
            {
                'name': 'Mysore', 'state': 'Karnataka', 'rating': 4.4,
                'description': "Mysore is known for its royal heritage, magnificent Mysore Palace, and vibrant silk industry. The city hosts the spectacular Dussehra festival. Chamundi Hill, Brindavan Gardens, and St. Philomena's Church are major attractions. Mysore is also a hub for yoga and sandalwood products.",
                'best_time': 'October to March', 'approximate_budget': 9000,
                'latitude': 12.2958, 'longitude': 76.6394, 'popularity': 72, 'is_featured': False,
            },
            {
                'name': 'Andaman and Nicobar Islands', 'state': 'Union Territory', 'rating': 4.7,
                'description': "The Andaman Islands offer pristine beaches, crystal-clear turquoise waters, and world-class scuba diving. Port Blair, Havelock Island, and Neil Island are popular destinations. The Cellular Hill Museum, Radhanagar Beach, and coral reefs make it a tropical paradise.",
                'best_time': 'November to April', 'approximate_budget': 30000,
                'latitude': 11.7401, 'longitude': 92.6586, 'popularity': 75, 'is_featured': False,
            },
            {
                'name': 'Shimla', 'state': 'Himachal Pradesh', 'rating': 4.4,
                'description': "Shimla, the former summer capital of British India, is a beautiful hill station with colonial architecture, bustling markets, and panoramic mountain views. The Ridge, Mall Road, Christ Church, and Jakhu Temple are highlights. The Kalka-Shimla toy train offers a scenic journey.",
                'best_time': 'March to June, October to February', 'approximate_budget': 13000,
                'latitude': 31.1048, 'longitude': 77.1734, 'popularity': 79, 'is_featured': False,
            },
            {
                'name': 'Varanasi', 'state': 'Uttar Pradesh', 'rating': 4.3,
                'description': "Varanasi, one of the world's oldest continuously inhabited cities, is the spiritual capital of India. Situated on the banks of the Ganges, it features ancient ghats, temples, and the mesmerizing Ganga Aarti. Sarnath, where Buddha gave his first sermon, is nearby.",
                'best_time': 'October to March', 'approximate_budget': 8000,
                'latitude': 25.3176, 'longitude': 82.9739, 'popularity': 76, 'is_featured': False,
            },
        ]

        destinations = {}
        for data in dests_data:
            dest = Destination.objects.create(**data)
            destinations[dest.name] = dest
        self.stdout.write(f'    Created {len(destinations)} destinations')
        return destinations

    def _seed_places(self, destinations):
        self.stdout.write('  Seeding attractions...')
        places_data = {
            'Goa': [
                ('Baga Beach', 'beach', 'One of Goa\'s most popular beaches known for water sports, beach shacks, and vibrant nightlife.', 4.4, 0, '06:00', '22:00', 3.0, 15.5497, 73.7534, 90),
                ('Basilica of Bom Jesus', 'historical', 'A UNESCO World Heritage Site housing the remains of St. Francis Xavier. A baroque architectural marvel.', 4.6, 50, '09:00', '18:00', 1.5, 15.5005, 73.9117, 85),
                ('Dudhsagar Falls', 'nature', 'A four-tiered waterfall on the Mandovi River, creating a spectacular sight during monsoon.', 4.5, 400, '08:00', '17:00', 4.0, 15.3457, 74.1289, 80),
                ('Anjuna Flea Market', 'shopping', 'A vibrant Wednesday market offering souvenirs, jewelry, clothes, and Goan handicrafts.', 4.0, 0, '08:00', '18:00', 2.0, 15.5758, 73.7372, 65),
                ('Fort Aguada', 'historical', 'A 17th-century Portuguese fort with panoramic views of the Arabian Sea.', 4.3, 0, '09:00', '18:00', 1.5, 15.4922, 73.7686, 70),
                ('Water Sports at Calangute', 'adventure', 'Para-sailing, jet ski, banana boat rides, and more at Goa\'s Queen of Beaches.', 4.2, 1500, '09:00', '17:00', 3.0, 15.5440, 73.7553, 75),
            ],
            'Jaipur': [
                ('Amber Fort', 'historical', 'A majestic hilltop fort with intricate mirror work and stunning views of Maota Lake.', 4.7, 200, '08:00', '17:30', 3.0, 26.9855, 75.8513, 95),
                ('Hawa Mahal', 'monument', 'The Palace of Winds with 953 small windows allowing royal ladies to observe street life.', 4.5, 50, '09:00', '17:00', 1.0, 26.9239, 75.8267, 88),
                ('City Palace', 'culture', 'A grand palace complex blending Rajput and Mughal architecture, still a royal residence.', 4.6, 200, '09:30', '17:00', 2.5, 26.9256, 75.8245, 90),
                ('Jantar Mantar', 'historical', 'A UNESCO World Heritage astronomical observatory with massive stone instruments.', 4.4, 50, '09:00', '17:00', 1.5, 26.9245, 75.8243, 78),
                ('Johari Bazaar', 'shopping', 'Jaipur\'s famous jewelry market known for gemstones, Kundan, and Meenakari work.', 4.2, 0, '10:00', '20:00', 2.0, 26.9190, 75.8290, 70),
                ('Nahargarh Fort', 'adventure', 'A hilltop fort offering breathtaking sunset views over Jaipur city.', 4.5, 50, '09:00', '17:00', 2.0, 26.9376, 75.8170, 82),
            ],
            'Manali': [
                ('Solang Valley', 'adventure', 'A paradise for adventure sports: skiing, paragliding, zorbing, and ATV rides.', 4.6, 500, '09:00', '18:00', 4.0, 32.3170, 77.1590, 92),
                ('Hadimba Temple', 'religious', 'An ancient cedar wood temple dedicated to Goddess Hadimba, surrounded by forests.', 4.4, 0, '08:00', '18:00', 1.0, 32.2480, 77.1880, 80),
                ('Rohtang Pass', 'nature', 'A high mountain pass offering snow activities and panoramic Himalayan views.', 4.7, 0, '07:00', '16:00', 5.0, 32.3620, 77.1460, 85),
                ('Old Manali', 'culture', 'A charming village with cafes, apple orchards, and a laid-back mountain vibe.', 4.3, 0, '08:00', '20:00', 2.0, 32.2650, 77.1700, 75),
                ('Vashisht Hot Springs', 'nature', 'Natural hot water springs believed to have medicinal properties.', 4.2, 0, '07:00', '19:00', 1.5, 32.2550, 77.2000, 68),
                ('Manikaran Sahib', 'religious', 'A revered Sikh gurudwara with hot springs and stunning mountain views.', 4.5, 0, '06:00', '20:00', 2.0, 32.0340, 77.3450, 72),
            ],
            'Kerala': [
                ('Alleppey Backwaters', 'nature', 'A network of tranquil canals and lagoons best explored on traditional houseboats.', 4.8, 3000, '08:00', '18:00', 8.0, 9.4981, 76.3388, 95),
                ('Munnar Tea Gardens', 'nature', 'Rolling hills carpeted with tea plantations offering breathtaking landscapes.', 4.7, 0, '06:00', '18:00', 4.0, 10.0889, 77.0595, 90),
                ('Athirapally Waterfalls', 'nature', 'Known as the Niagara of India, a stunning 80-foot waterfall in lush forests.', 4.5, 50, '08:00', '17:00', 2.0, 10.2843, 76.5678, 78),
                ('Fort Kochi', 'historical', 'A historic area with colonial-era buildings, Chinese fishing nets, and art cafes.', 4.4, 0, '08:00', '19:00', 3.0, 9.9655, 76.2423, 82),
                ('Kathakali Show', 'culture', 'Traditional Kerala dance-drama with elaborate costumes and makeup.', 4.6, 300, '18:00', '20:00', 2.0, 9.9655, 76.2423, 72),
                ('Periyar Wildlife Sanctuary', 'wildlife', 'A tiger and elephant reserve offering boat safaris and jungle treks.', 4.5, 300, '07:00', '17:00', 4.0, 9.5150, 77.1450, 80),
            ],
            'Agra': [
                ('Taj Mahal', 'monument', 'A UNESCO World Heritage Site and one of the Seven Wonders of the World.', 4.8, 250, '06:00', '19:00', 3.0, 27.1751, 78.0421, 100),
                ('Agra Fort', 'historical', 'A UNESCO World Heritage fort with stunning Mughal architecture and history.', 4.6, 250, '06:00', '18:00', 2.5, 27.1808, 78.0302, 88),
                ('Fatehpur Sikri', 'historical', 'An abandoned Mughal city with stunning red sandstone architecture.', 4.5, 200, '08:00', '18:00', 3.0, 27.0940, 77.6690, 75),
                ('Itmad-ud-Daulah Tomb', 'monument', 'A beautiful marble tomb known as the Baby Taj, a precursor to the Taj Mahal.', 4.4, 100, '08:00', '18:00', 1.0, 27.2030, 78.0480, 68),
                ('Mehtab Bagh', 'nature', 'Gardens offering stunning sunset views of the Taj Mahal across the Yamuna.', 4.3, 25, '06:00', '19:00', 1.5, 27.1740, 78.0490, 70),
                ('Kinari Bazaar', 'shopping', 'A vibrant market near Jama Masjid offering handicrafts, jewelry, and sweets.', 4.0, 0, '10:00', '20:00', 1.5, 27.1940, 78.0050, 60),
            ],
            'Darjeeling': [
                ('Tiger Hill Sunrise', 'nature', 'A viewpoint offering spectacular sunrise views over Kanchenjunga and Everest.', 4.7, 200, '04:00', '08:00', 3.0, 27.0240, 88.2650, 90),
                ('Darjeeling Himalayan Railway', 'culture', 'A UNESCO World Heritage toy train ride through scenic mountain routes.', 4.6, 150, '08:00', '17:00', 2.0, 27.0350, 88.2650, 85),
                ('Batasia Loop', 'nature', 'A spiral railway loop with gardens and panoramic views of Darjeeling.', 4.4, 20, '08:00', '18:00', 1.0, 27.0430, 88.2740, 72),
                ('Peace Pagoda', 'religious', 'A serene Buddhist stupa with beautiful views of the surrounding hills.', 4.5, 0, '07:00', '18:00', 1.0, 27.0410, 88.2520, 75),
                ('Happy Valley Tea Estate', 'culture', 'A historic tea plantation offering guided tours of the tea-making process.', 4.4, 100, '09:00', '16:00', 2.0, 27.0450, 88.2720, 70),
                ('Himalayan Mountaineering Institute', 'culture', 'A museum and institute dedicated to mountaineering history and Tenzing Norgay.', 4.5, 60, '09:00', '17:00', 2.0, 27.0450, 88.2650, 72),
            ],
            'Rishikesh': [
                ('Laxman Jhula', 'monument', 'An iconic suspension bridge over the Ganges with temple views.', 4.4, 0, '06:00', '20:00', 1.0, 30.1070, 78.3230, 80),
                ('Triveni Ghat', 'religious', 'The most sacred ghat for the evening Ganga Aarti.', 4.6, 0, '05:00', '21:00', 1.5, 30.1075, 78.2940, 85),
                ('River Rafting', 'adventure', 'Thrilling white water rafting on the Ganges through scenic gorges.', 4.7, 1000, '08:00', '16:00', 3.0, 30.1150, 78.3300, 90),
                ('Beatles Ashram', 'culture', 'An abandoned ashram where the Beatles stayed, now an art-filled nature park.', 4.3, 150, '08:00', '17:00', 1.5, 30.1200, 78.3200, 65),
                ('Neelkanth Mahadev Temple', 'religious', 'A sacred Shiva temple nestled in the forested hills above Rishikesh.', 4.5, 0, '05:00', '20:00', 2.0, 30.1450, 78.3500, 70),
                ('Bungee Jumping at Mohanchatti', 'adventure', 'India\'s highest bungee jumping platform at 83 meters.', 4.6, 3500, '09:00', '16:00', 3.0, 30.0800, 78.3800, 78),
            ],
            'Udaipur': [
                ('City Palace', 'historical', "India's largest royal palace complex, showcasing Rajput architecture.", 4.7, 300, '09:30', '17:30', 3.0, 24.5750, 73.6800, 92),
                ('Lake Pichola Boat Ride', 'nature', 'A scenic boat ride on the beautiful lake with palace views.', 4.6, 300, '09:00', '18:00', 1.5, 24.5650, 73.6750, 88),
                ('Jagdish Temple', 'religious', 'A 17th-century Indo-Aryan temple dedicated to Lord Vishnu.', 4.5, 0, '05:00', '21:00', 1.0, 24.5740, 73.6830, 78),
                ('Saheliyon Ki Bari', 'culture', 'A beautiful garden with fountains, lotus pools, and marble pavilions.', 4.3, 30, '09:00', '18:00', 1.0, 24.6040, 73.6900, 68),
                ('Bagore Ki Haveli', 'culture', 'A restored haveli with a museum and cultural evening shows.', 4.5, 80, '10:00', '18:30', 1.5, 24.5760, 73.6770, 72),
                ('Sajjangarh Wildlife Sanctuary', 'wildlife', 'A hilltop sanctuary with views of lakes and the Aravalli range.', 4.3, 50, '08:00', '17:00', 2.0, 24.5800, 73.6400, 65),
            ],
            'Mysore': [
                ('Mysore Palace', 'monument', 'A breathtaking royal palace illuminated with 97,000 lights on Sundays.', 4.7, 70, '10:00', '17:30', 2.5, 12.3050, 76.6550, 95),
                ('Chamundi Hill', 'religious', 'A hilltop temple with panoramic views of Mysore city.', 4.5, 50, '07:00', '19:00', 2.0, 12.2780, 76.6700, 80),
                ('Brindavan Gardens', 'nature', 'Illuminated gardens with musical fountain shows in the evening.', 4.4, 50, '18:00', '21:00', 2.0, 12.4240, 76.5680, 75),
                ('St. Philomena Church', 'culture', 'A neo-gothic church inspired by Cologne Cathedral.', 4.3, 0, '08:00', '18:00', 1.0, 12.3180, 76.6420, 65),
                ('Mysore Zoo', 'wildlife', 'One of India\'s oldest and most well-maintained zoos.', 4.5, 60, '08:30', '17:30', 3.0, 12.2950, 76.6700, 78),
                ('Devaraja Market', 'shopping', 'A vibrant traditional market with flowers, fruits, and sandalwood.', 4.2, 0, '07:00', '20:00', 1.5, 12.3100, 76.6580, 62),
            ],
            'Andaman and Nicobar Islands': [
                ('Radhanagar Beach', 'beach', "Asia's best beach with turquoise waters and white sand.", 4.8, 0, '06:00', '18:00', 3.0, 12.0150, 92.9800, 95),
                ('Cellular Jail', 'historical', 'A colonial prison with a moving light and sound show.', 4.6, 30, '09:00', '17:00', 2.0, 11.6730, 92.7460, 88),
                ('Scuba Diving at Havelock', 'adventure', 'World-class scuba diving among coral reefs and marine life.', 4.7, 3500, '08:00', '16:00', 4.0, 12.0150, 92.9800, 90),
                ('Ross Island', 'historical', 'Abandoned British colonial ruins reclaimed by nature.', 4.4, 300, '08:00', '17:00', 2.0, 11.6800, 92.7600, 72),
                ('Elephant Beach', 'beach', 'Snorkeling and water sports in crystal-clear waters.', 4.6, 500, '08:00', '17:00', 3.0, 12.0400, 92.9950, 80),
                ('Chidiya Tapu Sunset', 'nature', 'A serene spot for spectacular sunset views.', 4.5, 0, '15:00', '19:00', 1.5, 11.4880, 92.6960, 70),
            ],
            'Shimla': [
                ('The Ridge', 'culture', 'An open space at the heart of Shimla with colonial-era buildings.', 4.4, 0, '06:00', '21:00', 1.5, 31.1050, 77.1730, 80),
                ('Mall Road', 'shopping', 'Shimla\'s main shopping street with cafes, shops, and colonial charm.', 4.3, 0, '09:00', '21:00', 2.0, 31.1040, 77.1700, 82),
                ('Jakhu Temple', 'religious', 'A hilltop Hanuman temple with a giant statue and panoramic views.', 4.5, 0, '07:00', '19:00', 2.0, 31.1080, 77.1820, 75),
                ('Kufri Adventure Park', 'adventure', 'Skiing in winter and adventure activities in summer.', 4.3, 300, '09:00', '17:00', 3.0, 31.1010, 77.2570, 70),
                ('Christ Church', 'culture', 'A beautiful neo-gothic church on the Ridge.', 4.4, 0, '08:00', '18:00', 0.5, 31.1060, 77.1730, 68),
                ('Kalka Shimla Toy Train', 'adventure', 'A UNESCO heritage narrow-gauge train through 102 tunnels.', 4.6, 200, '07:00', '14:00', 5.0, 31.1070, 77.1740, 78),
            ],
            'Varanasi': [
                ('Dashashwamedh Ghat', 'religious', 'The main ghat hosting the spectacular Ganga Aarti every evening.', 4.7, 0, '05:00', '21:00', 2.0, 25.3100, 83.0100, 90),
                ('Kashi Vishwanath Temple', 'religious', 'One of the 12 Jyotirlingas, a sacred Shiva temple.', 4.6, 0, '04:00', '22:00', 1.5, 25.3120, 83.0090, 88),
                ('Sarnath', 'historical', 'Where Buddha gave his first sermon, with ancient stupas and a museum.', 4.5, 50, '08:00', '17:00', 3.0, 25.3730, 83.0240, 78),
                ('Boat Ride on the Ganges', 'nature', 'A sunrise boat ride past ancient ghats and temples.', 4.6, 300, '05:00', '18:00', 1.5, 25.3100, 83.0100, 85),
                ('Banaras Hindu University', 'culture', 'One of Asia\'s largest residential universities with a beautiful campus.', 4.3, 0, '08:00', '17:00', 2.0, 25.2680, 82.9900, 65),
                ('Silk Weaving Workshop', 'shopping', 'Visit traditional weavers creating famous Banarasi silk sarees.', 4.2, 0, '10:00', '18:00', 1.5, 25.3150, 83.0120, 60),
            ],
        }

        count = 0
        for dest_name, places_list in places_data.items():
            dest = destinations.get(dest_name)
            if not dest:
                continue
            for p in places_list:
                TouristPlace.objects.create(
                    destination=dest, name=p[0], category=p[1], description=p[2],
                    rating=p[3], entry_fee=p[4], opening_time=p[5], closing_time=p[6],
                    visit_duration=p[7], family_friendly=True,
                    latitude=p[8], longitude=p[9], popularity=p[10],
                )
                count += 1
        self.stdout.write(f'    Created {count} attractions')

    def _seed_hotels(self, destinations):
        self.stdout.write('  Seeding hotels...')
        hotels_data = {
            'Goa': [
                ('Taj Fort Aguada Resort', 5, 4.7, 18000, 'premium', 'Wifi,Pool,Spa,Gym,Restaurant,Bar,Beach Access,Parking', True, 'https://www.booking.com/searchresults.html?ss=Goa', 15.4920, 73.7686),
                ('Novotel Goa Resort', 4, 4.4, 7500, 'moderate', 'Wifi,Pool,Gym,Restaurant,Bar,Parking', True, 'https://www.booking.com/searchresults.html?ss=Goa', 15.5440, 73.7553),
                ('Hotel goa-pride', 3, 4.1, 2500, 'budget', 'Wifi,Restaurant,Parking', True, 'https://www.booking.com/searchresults.html?ss=Goa', 15.4900, 73.7600),
                ('The Leela Goa', 5, 4.8, 22000, 'premium', 'Wifi,Pool,Spa,Gym,Restaurant,Bar,Beach Access,Parking', True, 'https://www.booking.com/searchresults.html?ss=Goa', 15.5000, 74.0000),
                ('Resort Primo Bom', 3, 4.0, 3200, 'moderate', 'Wifi,Pool,Restaurant,Parking', True, '', 15.5100, 73.8200),
            ],
            'Jaipur': [
                ('Rambagh Palace', 5, 4.8, 25000, 'premium', 'Wifi,Pool,Spa,Gym,Restaurant,Bar,Parking', True, 'https://www.booking.com/searchresults.html?ss=Jaipur', 26.8950, 75.8050),
                ('Holiday Inn Jaipur City Centre', 4, 4.3, 6500, 'moderate', 'Wifi,Pool,Gym,Restaurant,Parking', True, 'https://www.booking.com/searchresults.html?ss=Jaipur', 26.9150, 75.8000),
                ('Umaid Mahal Heritage Hotel', 3, 4.2, 2800, 'budget', 'Wifi,Restaurant,Parking', True, '', 26.9200, 75.8300),
                ('ITC Rajputana', 5, 4.6, 15000, 'premium', 'Wifi,Pool,Spa,Gym,Restaurant,Bar,Parking', True, 'https://www.booking.com/searchresults.html?ss=Jaipur', 26.9500, 75.7900),
                ('Pearl Palace Heritage', 2, 3.9, 1200, 'budget', 'Wifi,Parking', True, '', 26.9180, 75.8250),
            ],
            'Manali': [
                ('The Himalayan', 5, 4.6, 12000, 'premium', 'Wifi,Pool,Spa,Gym,Restaurant,Parking', True, 'https://www.booking.com/searchresults.html?ss=Manali', 32.2400, 77.1900),
                ('Apple Country Resort', 4, 4.3, 5500, 'moderate', 'Wifi,Restaurant,Parking', True, '', 32.2500, 77.1800),
                ('Hotel Holiday Home', 3, 4.0, 2200, 'budget', 'Wifi,Restaurant,Parking', True, '', 32.2600, 77.1700),
                ('Manu Allaya Resort', 4, 4.2, 4800, 'moderate', 'Wifi,Pool,Restaurant,Parking', True, 'https://www.booking.com/searchresults.html?ss=Manali', 32.2550, 77.1750),
                ('Zostel Manali', 2, 3.8, 800, 'budget', 'Wifi,Parking', False, '', 32.2400, 77.1600),
            ],
            'Kerala': [
                ('Taj Malabar Resort', 5, 4.7, 18000, 'premium', 'Wifi,Pool,Spa,Gym,Restaurant,Bar,Parking', True, 'https://www.booking.com/searchresults.html?ss=Kerala', 9.9655, 76.2423),
                ('Coconut Bay Resort', 4, 4.4, 6000, 'moderate', 'Wifi,Pool,Restaurant,Parking', True, '', 9.4981, 76.3388),
                ('Treebo Fort House', 3, 4.0, 2500, 'budget', 'Wifi,Restaurant,Parking', True, '', 9.9655, 76.2400),
                ('Spice Village Resort', 4, 4.5, 8000, 'moderate', 'Wifi,Pool,Restaurant,Parking', True, 'https://www.booking.com/searchresults.html?ss=Kerala', 9.5150, 77.1450),
                ('Munnar Tea County', 3, 4.1, 3500, 'budget', 'Wifi,Restaurant,Parking', True, '', 10.0889, 77.0595),
            ],
            'Agra': [
                ('The Oberoi Amarvilas', 5, 4.9, 30000, 'premium', 'Wifi,Pool,Spa,Gym,Restaurant,Bar,Parking', True, 'https://www.booking.com/searchresults.html?ss=Agra', 27.1750, 78.0450),
                ('DoubleTree by Hilton', 4, 4.4, 7000, 'moderate', 'Wifi,Pool,Gym,Restaurant,Parking', True, 'https://www.booking.com/searchresults.html?ss=Agra', 27.1900, 78.0100),
                ('Hotel Taj Resorts', 3, 4.1, 3000, 'budget', 'Wifi,Pool,Restaurant,Parking', True, '', 27.1700, 78.0400),
                ('Trident Agra', 5, 4.6, 14000, 'premium', 'Wifi,Pool,Spa,Restaurant,Parking', True, 'https://www.booking.com/searchresults.html?ss=Agra', 27.1600, 78.0300),
                ('Hotel Sidhartha', 2, 3.7, 1000, 'budget', 'Wifi,Parking', True, '', 27.1650, 78.0350),
            ],
            'Darjeeling': [
                ('Mayfair Darjeeling', 5, 4.6, 14000, 'premium', 'Wifi,Pool,Spa,Restaurant,Bar,Parking', True, 'https://www.booking.com/searchresults.html?ss=Darjeeling', 27.0400, 88.2700),
                ('Windamere Hotel', 4, 4.5, 8000, 'moderate', 'Wifi,Restaurant,Bar,Parking', True, '', 27.0450, 88.2650),
                ('Hotel Lunar', 3, 4.0, 2800, 'budget', 'Wifi,Restaurant,Parking', True, '', 27.0350, 88.2650),
                ('Sinclair Darjeeling', 4, 4.2, 5500, 'moderate', 'Wifi,Pool,Restaurant,Parking', True, 'https://www.booking.com/searchresults.html?ss=Darjeeling', 27.0500, 88.2600),
                ('Hotel Seven Seas', 2, 3.6, 900, 'budget', 'Wifi,Parking', False, '', 27.0300, 88.2600),
            ],
            'Rishikesh': [
                ('Ananda in the Himalayas', 5, 4.8, 28000, 'premium', 'Wifi,Pool,Spa,Gym,Restaurant,Parking', True, 'https://www.booking.com/searchresults.html?ss=Rishikesh', 30.1070, 78.3100),
                ('Aloha on the Ganges', 4, 4.4, 6500, 'moderate', 'Wifi,Pool,Restaurant,Parking', True, '', 30.1100, 78.3200),
                ('Hotel Ganga View', 3, 4.0, 2200, 'budget', 'Wifi,Restaurant,Parking', True, '', 30.1080, 78.3230),
                ('EllBee Ganga View', 4, 4.3, 5000, 'moderate', 'Wifi,Pool,Restaurant,Parking', True, 'https://www.booking.com/searchresults.html?ss=Rishikesh', 30.1050, 78.2950),
                ('Zostel Rishikesh', 2, 3.8, 700, 'budget', 'Wifi,Parking', False, '', 30.1150, 78.3300),
            ],
            'Udaipur': [
                ('Taj Lake Palace', 5, 4.9, 35000, 'premium', 'Wifi,Pool,Spa,Gym,Restaurant,Bar,Parking', True, 'https://www.booking.com/searchresults.html?ss=Udaipur', 24.5750, 73.6800),
                ('The Leela Palace Udaipur', 5, 4.7, 22000, 'premium', 'Wifi,Pool,Spa,Gym,Restaurant,Bar,Parking', True, 'https://www.booking.com/searchresults.html?ss=Udaipur', 24.5700, 73.6750),
                ('Hotel Udai Kothi', 4, 4.3, 5500, 'moderate', 'Wifi,Pool,Restaurant,Parking', True, '', 24.5800, 73.6900),
                ('Mewar Haveli', 3, 4.0, 2500, 'budget', 'Wifi,Restaurant,Parking', True, '', 24.5750, 73.6850),
                ('Jagat Retreat', 2, 3.7, 1100, 'budget', 'Wifi,Parking', True, '', 24.5700, 73.6700),
            ],
            'Mysore': [
                ('Radisson Blu Plaza', 5, 4.6, 12000, 'premium', 'Wifi,Pool,Spa,Gym,Restaurant,Parking', True, 'https://www.booking.com/searchresults.html?ss=Mysore', 12.3100, 76.6600),
                ('Hotel Pai Vista', 4, 4.3, 4500, 'moderate', 'Wifi,Pool,Restaurant,Parking', True, 'https://www.booking.com/searchresults.html?ss=Mysore', 12.3050, 76.6550),
                ('Hotel Roo Pristine', 3, 4.0, 2000, 'budget', 'Wifi,Restaurant,Parking', True, '', 12.3000, 76.6500),
                ('Grand Mercure Mysuru', 4, 4.4, 6000, 'moderate', 'Wifi,Pool,Gym,Restaurant,Parking', True, '', 12.3150, 76.6650),
                ('Hotel Krishna Residency', 2, 3.6, 800, 'budget', 'Wifi,Parking', True, '', 12.2950, 76.6450),
            ],
            'Andaman and Nicobar Islands': [
                ('Taj Exotica Andaman', 5, 4.7, 25000, 'premium', 'Wifi,Pool,Spa,Gym,Restaurant,Bar,Beach Access,Parking', True, 'https://www.booking.com/searchresults.html?ss=Andaman', 12.0150, 92.9800),
                ('Sea Shell Havelock', 4, 4.4, 8000, 'moderate', 'Wifi,Pool,Restaurant,Bar,Parking', True, 'https://www.booking.com/searchresults.html?ss=Andaman', 12.0200, 92.9850),
                ('Hotel Sentinel Port Blair', 3, 4.0, 3500, 'budget', 'Wifi,Restaurant,Parking', True, '', 11.6730, 92.7460),
                ('Barefoot at Havelock', 4, 4.5, 9000, 'moderate', 'Wifi,Restaurant,Beach Access,Parking', True, '', 12.0150, 92.9750),
                ('Sea Princess Beach Resort', 3, 3.9, 3000, 'budget', 'Wifi,Restaurant,Parking', True, '', 11.6800, 92.7500),
            ],
            'Shimla': [
                ('The Oberoi Wildflower Hall', 5, 4.8, 28000, 'premium', 'Wifi,Pool,Spa,Gym,Restaurant,Bar,Parking', True, 'https://www.booking.com/searchresults.html?ss=Shimla', 31.1000, 77.2000),
                ('Clarkes Hotel', 4, 4.3, 7000, 'moderate', 'Wifi,Restaurant,Bar,Parking', True, 'https://www.booking.com/searchresults.html?ss=Shimla', 31.1050, 77.1730),
                ('Hotel Willow Banks', 3, 4.1, 3000, 'budget', 'Wifi,Restaurant,Parking', True, '', 31.1040, 77.1700),
                ('East Bourne Resort', 4, 4.2, 5500, 'moderate', 'Wifi,Pool,Restaurant,Parking', True, '', 31.0900, 77.1600),
                ('Hotel Sangeet', 2, 3.5, 900, 'budget', 'Wifi,Parking', True, '', 31.1020, 77.1750),
            ],
            'Varanasi': [
                ('Taj Nadesar Palace', 5, 4.7, 25000, 'premium', 'Wifi,Pool,Spa,Gym,Restaurant,Bar,Parking', True, 'https://www.booking.com/searchresults.html?ss=Varanasi', 25.3300, 83.0100),
                ('Ramada Plaza JHV', 4, 4.3, 6000, 'moderate', 'Wifi,Pool,Gym,Restaurant,Parking', True, 'https://www.booking.com/searchresults.html?ss=Varanasi', 25.3200, 83.0000),
                ('Hotel Alka Ganges View', 3, 4.1, 2500, 'budget', 'Wifi,Restaurant,Parking', True, '', 25.3100, 83.0100),
                ('BrijRama Palace', 5, 4.6, 18000, 'premium', 'Wifi,Pool,Restaurant,Bar,Parking', True, 'https://www.booking.com/searchresults.html?ss=Varanasi', 25.3050, 83.0080),
                ('Hotel Ganges Grand', 2, 3.6, 1000, 'budget', 'Wifi,Parking', True, '', 25.3150, 83.0150),
            ],
        }

        count = 0
        for dest_name, hotels_list in hotels_data.items():
            dest = destinations.get(dest_name)
            if not dest:
                continue
            for h in hotels_list:
                Hotel.objects.create(
                    destination=dest, name=h[0], star_rating=h[1], rating=h[2],
                    price_per_night=h[3], price_category=h[4], amenities=h[5],
                    family_friendly=h[6], booking_url=h[7], latitude=h[8], longitude=h[9],
                )
                count += 1
        self.stdout.write(f'    Created {count} hotels')

    def _seed_restaurants(self, destinations):
        self.stdout.write('  Seeding restaurants...')
        restaurants_data = {
            'Goa': [
                ('Thalassa', 'Mediterranean, Greek, Seafood', 'both', '$$$', 4.5, '12:00', '23:00', True, 15.5440, 73.7553),
                ('Fisherman\'s Wharf', 'Goan, Seafood, Indian', 'both', '$$', 4.3, '12:00', '23:00', True, 15.4900, 73.7600),
                ('Vinayak Family Restaurant', 'Indian, South Indian, Gujarati', 'veg', '$', 4.0, '08:00', '22:00', True, 15.5000, 73.8200),
                ('Cafe Chocolatti', 'Continental, Cafe, Desserts', 'veg', '$$', 4.2, '09:00', '21:00', True, 15.4950, 73.7650),
                ('Britto\'s Bar & Restaurant', 'Goan, Seafood, Bar', 'both', '$$', 4.4, '10:00', '23:30', True, 15.5497, 73.7534),
            ],
            'Jaipur': [
                ('Chokhi Dhani', 'Rajasthani, North Indian', 'veg', '$$', 4.4, '17:00', '23:00', True, 26.8800, 75.8700),
                ('Suvarna Mahal', 'Royal Rajasthani, Mughlai', 'both', '$$$', 4.5, '19:00', '23:00', True, 26.9256, 75.8245),
                ('Rawat Mishthan Bhandar', 'Rajasthani, Sweets, Snacks', 'veg', '$', 4.2, '08:00', '22:00', True, 26.9200, 75.8300),
                ('Padao Restaurant', 'North Indian, Chinese', 'both', '$$', 4.0, '11:00', '23:00', True, 26.9100, 75.8000),
                ('Curious Life Coffee Roasters', 'Cafe, Continental', 'veg', '$$', 4.3, '09:00', '22:00', True, 26.9150, 75.8100),
            ],
            'Manali': [
                ('Cafe 1947', 'Continental, Italian, Indian', 'both', '$$', 4.4, '10:00', '23:00', True, 32.2480, 77.1880),
                ('Johnson\'s Cafe', 'Continental, North Indian, Bar', 'both', '$$$', 4.3, '10:00', '23:00', True, 32.2500, 77.1800),
                ('Chopsticks', 'Tibetan, Chinese, Asian', 'both', '$$', 4.2, '10:00', '22:00', True, 32.2400, 77.1900),
                ('Singing Donkey', 'Cafe, Healthy, Vegan', 'veg', '$', 4.1, '08:00', '21:00', True, 32.2650, 77.1700),
                ('Sher-e-Punjab', 'Punjabi, North Indian', 'both', '$$', 4.0, '09:00', '22:30', True, 32.2550, 77.1750),
            ],
            'Kerala': [
                ('Malabar Junction', 'Kerala, South Indian, Seafood', 'both', '$$', 4.4, '12:00', '22:30', True, 9.9655, 76.2423),
                ('Fort House Restaurant', 'Kerala, Seafood', 'both', '$$', 4.3, '12:00', '22:00', True, 9.9655, 76.2423),
                ('Saravana Bhavan', 'South Indian, Vegetarian', 'veg', '$', 4.2, '07:00', '22:00', True, 9.9700, 76.2500),
                ('The Rice Boat', 'Kerala, Seafood, Fine Dining', 'both', '$$$', 4.6, '12:30', '22:30', True, 9.9655, 76.2423),
                ('Kayees Biryani', 'Mughlai, Kerala, Biryani', 'non_veg', '$', 4.1, '08:00', '21:00', True, 9.9655, 76.2400),
            ],
            'Agra': [
                ('Pinch of Spice', 'North Indian, Mughlai', 'both', '$$', 4.3, '11:00', '23:00', True, 27.1900, 78.0100),
                ('Joney\'s Place', 'Indian, Continental', 'both', '$', 4.2, '08:00', '22:00', True, 27.1750, 78.0400),
                ('Devagram Snacks', 'Indian, Street Food, Sweets', 'veg', '$', 4.0, '09:00', '21:00', True, 27.1700, 78.0400),
                ('Esphahan', 'Mughlai, Royal Dining', 'both', '$$$', 4.5, '19:00', '23:00', True, 27.1750, 78.0450),
                ('Bake Fish fry', 'Seafood, Indian', 'non_veg', '$', 4.0, '10:00', '22:00', True, 27.1800, 78.0200),
            ],
            'Darjeeling': [
                ('Glenary\'s', 'Continental, Bakery, Cafe', 'both', '$$', 4.4, '08:00', '21:00', True, 27.0400, 88.2700),
                ('Keventers', 'Continental, Snacks', 'both', '$', 4.2, '08:00', '20:00', True, 27.0400, 88.2700),
                ('Sonam\'s Kitchen', 'Tibetan, Chinese, Indian', 'both', '$', 4.3, '07:00', '21:00', True, 27.0450, 88.2650),
                ('Kunga Restaurant', 'Tibetan, Chinese', 'both', '$', 4.1, '10:00', '21:00', True, 27.0350, 88.2650),
                ('Gatty\'s Cafe', 'Continental, Indian, Bar', 'both', '$$', 4.3, '10:00', '22:00', True, 27.0450, 88.2600),
            ],
            'Rishikesh': [
                ('Chotiwala Restaurant', 'North Indian, South Indian', 'veg', '$', 4.2, '07:00', '22:30', True, 30.1070, 78.2940),
                ('The Beatles Cafe', 'Continental, Israeli, Indian', 'veg', '$$', 4.4, '08:00', '22:00', True, 30.1100, 78.3200),
                ('Ayurpak Organic Kitchen', 'Ayurvedic, Healthy, Vegan', 'veg', '$$', 4.5, '07:00', '21:00', True, 30.1050, 78.3000),
                ('Sitting Elephant', 'Italian, Continental, Indian', 'veg', '$$', 4.3, '10:00', '22:00', True, 30.1080, 78.3230),
                ('Bistro Nirvana', 'Cafe, Healthy, Juice Bar', 'veg', '$', 4.1, '07:00', '20:00', True, 30.1150, 78.3300),
            ],
            'Udaipur': [
                ('Ambrai Restaurant', 'Rajasthani, North Indian', 'both', '$$$', 4.6, '10:00', '23:00', True, 24.5750, 73.6800),
                ('Jharokha Coffee Shop', 'Cafe, Continental', 'both', '$$', 4.3, '08:00', '22:00', True, 24.5750, 73.6800),
                ('Natraj Dining Hall', 'Rajasthani Thali, Pure Veg', 'veg', '$', 4.2, '08:00', '22:30', True, 24.5800, 73.6900),
                ('Upre Restaurant', 'North Indian, Rajasthani', 'both', '$$', 4.4, '10:00', '23:00', True, 24.5750, 73.6850),
                ('Tribute Restaurant', 'Rajasthani, Mughlai', 'both', '$$$', 4.5, '19:00', '23:00', True, 24.5700, 73.6750),
            ],
            'Mysore': [
                ('Mysore Mylari Hotel', 'South Indian, Dosa', 'veg', '$', 4.3, '06:30', '22:00', True, 12.3100, 76.6550),
                ('Oyster Bay', 'Seafood, North Indian', 'non_veg', '$$', 4.2, '12:00', '22:30', True, 12.3050, 76.6600),
                ('Vinayaka Mylari', 'South Indian, Thali', 'veg', '$', 4.1, '07:00', '21:00', True, 12.3000, 76.6500),
                ('The Old House', 'Continental, Cafe', 'both', '$$', 4.3, '09:00', '22:00', True, 12.3150, 76.6650),
                ('Tiger Trail', 'North Indian, Mughlai', 'both', '$$$', 4.4, '12:00', '23:00', True, 12.3100, 76.6600),
            ],
            'Andaman and Nicobar Islands': [
                ('Full Moon Cafe', 'Continental, Seafood, Indian', 'both', '$$', 4.4, '10:00', '22:00', True, 12.0150, 92.9800),
                ('Something Different', 'Seafood, Chinese, Indian', 'both', '$$', 4.3, '10:00', '22:30', True, 12.0200, 92.9850),
                ('Annapurna', 'South Indian, North Indian', 'veg', '$', 4.0, '07:00', '22:00', True, 11.6730, 92.7460),
                ('Sea Dragon', 'Seafood, Chinese', 'non_veg', '$$', 4.1, '11:00', '22:00', True, 11.6800, 92.7500),
                ('Bon Appetit', 'Continental, Indian', 'both', '$$$', 4.5, '12:00', '23:00', True, 12.0150, 92.9750),
            ],
            'Shimla': [
                ('Cafe Simla Times', 'Continental, Indian, Bar', 'both', '$$', 4.3, '10:00', '22:00', True, 31.1050, 77.1730),
                ('Baljees Restaurant', 'North Indian, South Indian', 'veg', '$', 4.1, '08:00', '22:00', True, 31.1040, 77.1700),
                ('The Devicos', 'North Indian, Chinese, Bar', 'both', '$$', 4.2, '11:00', '23:00', True, 31.1040, 77.1700),
                ('Wake & Bake Cafe', 'Cafe, Continental, Italian', 'veg', '$$', 4.4, '08:00', '22:00', True, 31.1050, 77.1730),
                ('Indian Coffee House', 'South Indian, Snacks', 'veg', '$', 4.0, '08:00', '21:00', True, 31.1020, 77.1750),
            ],
            'Varanasi': [
                ('Deena Chaat Bhandar', 'Street Food, Chaat', 'veg', '$', 4.4, '10:00', '22:00', True, 25.3150, 83.0120),
                ('Brown Bread Bakery', 'Bakery, Continental, Healthy', 'veg', '$$', 4.3, '07:00', '21:00', True, 25.3100, 83.0100),
                ('Ekashpa Restaurant', 'North Indian, South Indian', 'veg', '$', 4.0, '07:00', '22:00', True, 25.3150, 83.0150),
                ('Baati-E-Khaas', 'Rajasthani, North Indian', 'both', '$$', 4.2, '10:00', '22:30', True, 25.3100, 83.0100),
                ('The Great Kabab Factory', 'Mughlai, Kebabs, North Indian', 'both', '$$$', 4.5, '12:00', '23:00', True, 25.3200, 83.0000),
            ],
        }

        count = 0
        for dest_name, rests_list in restaurants_data.items():
            dest = destinations.get(dest_name)
            if not dest:
                continue
            for r in rests_list:
                Restaurant.objects.create(
                    destination=dest, name=r[0], cuisine=r[1], food_type=r[2],
                    price_range=r[3], rating=r[4], opening_time=r[5], closing_time=r[6],
                    family_friendly=r[7], latitude=r[8], longitude=r[9],
                )
                count += 1
        self.stdout.write(f'    Created {count} restaurants')

    def _seed_transportation(self, destinations):
        self.stdout.write('  Seeding transportation...')
        # source: Delhi as a common starting point
        source = 'Delhi'
        transport_data = [
            # Goa
            ('Goa', 'train', 1200, '26h', 1900, 'Moderate', 'Rajdhani Express to Madgaon'),
            ('Goa', 'flight', 4500, '2h 30m', 1500, 'High', 'Direct flights from Delhi to Dabolim/Mopa'),
            ('Goa', 'bus', 1800, '36h', 1900, 'Low', 'Volvo sleeper bus'),
            # Jaipur
            ('Jaipur', 'train', 500, '5h', 280, 'High', 'Shatabdi Express - fast and comfortable'),
            ('Jaipur', 'flight', 3000, '1h', 280, 'High', 'Direct flight'),
            ('Jaipur', 'bus', 600, '6h', 280, 'Moderate', 'Volvo AC bus'),
            ('Jaipur', 'car', 1500, '5h 30m', 280, 'High', 'NH48 highway, good roads'),
            # Manali
            ('Manali', 'bus', 1500, '14h', 570, 'Moderate', 'Volvo sleeper from Delhi'),
            ('Manali', 'flight', 6000, '4h', 570, 'High', 'Fly to Bhuntar + taxi'),
            ('Manali', 'car', 2500, '12h', 570, 'Moderate', 'Scenic mountain drive via Chandigarh'),
            # Kerala
            ('Kerala', 'train', 2500, '40h', 2800, 'Moderate', 'Kerala Express - long but scenic'),
            ('Kerala', 'flight', 7000, '3h 30m', 2800, 'High', 'Direct to Kochi/Trivandrum'),
            # Agra
            ('Agra', 'train', 300, '2h', 230, 'High', 'Gatimaan Express - fastest'),
            ('Agra', 'bus', 500, '4h', 230, 'Moderate', 'UPSRTC AC bus'),
            ('Agra', 'car', 1200, '3h 30m', 230, 'High', 'Yamuna Expressway'),
            # Darjeeling
            ('Darjeeling', 'train', 2000, '30h', 1500, 'Moderate', 'Train to NJP + toy train/taxi'),
            ('Darjeeling', 'flight', 7000, '5h', 1500, 'High', 'Fly to Bagdogra + taxi'),
            ('Darjeeling', 'bus', 2000, '28h', 1500, 'Low', 'Long bus journey'),
            # Rishikesh
            ('Rishikesh', 'train', 400, '6h', 240, 'High', 'Dehradun Shatabdi + taxi'),
            ('Rishikesh', 'bus', 600, '7h', 240, 'Moderate', 'Volvo bus'),
            ('Rishikesh', 'car', 1800, '6h', 240, 'High', 'Good highway roads'),
            # Udaipur
            ('Udaipur', 'train', 800, '12h', 660, 'Moderate', 'Chetak Express or Udaipur Express'),
            ('Udaipur', 'flight', 5000, '1h 30m', 660, 'High', 'Direct flight'),
            ('Udaipur', 'bus', 1200, '14h', 660, 'Low', 'Rajasthan roadways bus'),
            ('Udaipur', 'car', 3500, '11h', 660, 'Moderate', 'Via NH48'),
            # Mysore
            ('Mysore', 'train', 2500, '40h', 2100, 'Moderate', 'Swarna Jayanti Express'),
            ('Mysore', 'flight', 8000, '3h 30m', 2100, 'High', 'Fly to Bangalore + train/taxi'),
            # Andaman
            ('Andaman and Nicobar Islands', 'flight', 12000, '5h', 2500, 'High', 'Direct flight to Port Blair'),
            # Shimla
            ('Shimla', 'train', 500, '8h', 350, 'Moderate', 'Train to Kalka + toy train'),
            ('Shimla', 'bus', 800, '10h', 350, 'Moderate', 'HRTC Volvo bus'),
            ('Shimla', 'car', 2000, '8h', 350, 'High', 'Via Chandigarh highway'),
            # Varanasi
            ('Varanasi', 'train', 800, '12h', 780, 'Moderate', 'Many trains available'),
            ('Varanasi', 'flight', 5000, '1h 30m', 780, 'High', 'Direct flight'),
            ('Varanasi', 'bus', 1000, '14h', 780, 'Low', 'UPSRTC bus'),
            ('Varanasi', 'car', 3000, '12h', 780, 'Moderate', 'Via Agra-Lucknow expressway'),
        ]

        count = 0
        for t in transport_data:
            Transportation.objects.create(
                source=source, destination_name=t[0], transport_type=t[1],
                approximate_cost=t[2], approximate_duration=t[3], distance_km=t[4],
                comfort_level=t[5], notes=t[6],
            )
            count += 1
        self.stdout.write(f'    Created {count} transportation options')
