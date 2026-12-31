# Bengali Clickbait Dataset Collection from YouTube

## Intro

This is a research project that is intended to be submitted at the Q1 elseiver journals. Currently
there is no existing Bangla dataset on YouTube channels that includes both the title, transcript, 
and the thumbnail. Our goal is to create the first Bengali dataset of such form that includes these
information and determine whether a video is a clickbait or not.

## Rough Schema

```
    link: URL
    title: str             # In Bengali
    transcript: str        # In Bengali, please figure out how to download the audio
                           # given a video link and transcribe it using Gemini or some
                           # other google services. API will be provided upon request
    thumbnail: Image       
    tags: str              # Hashtags of the video
    channel: str           # YouTube channel it was scrapped from
    release_date: Date
    metadata: json
```

## Rough Methodology

First we select a few categories of channels to scrap videos from. These categories include

- News
- Entertainment
- Sports
- Tech

etc. Feel free to include more if you think there are more. We can have up to 15 categories of
channels. 

Once we select the topics, we scrap for top C channels (in terms of number of users subscribed)
and select the most recent V videos from those channels. Pull the data according to the schema from
those videos and compile all of them in a csv / excel file.

Once we are done, we should create a website that includes: `title`, `transript` and the `thumbnail`
(don't include channel name since certain channel names can create bias). The website should contain
some anti AI measure: for example, the labelers should see only one row at a time. They must label that
row before going to the next row and they can't come back and relabel the row again. The labeler will also
be given a rubric on how to label the datasets. We should decide on that rubric before making the website.

We should hire 3 labelers from the freelancing sites (we need to post these listings in a site) for these 
data labeling process. We will have approximately C * V data to label. We will take the majority vote for 
the clickbait label. Clickbait = 1 and Non-clickbait = 0. 

For now, assume C = 100 and V = 100 but they are subject to change if we need the need.

Then we should also benchmark from frontier AIs on this dataset to measure their accuracy, precision, recall
on this compared to human labelers. Possibly some model training is also in our mind. 

Please get started on it and let me know the blockers / questions if any!
