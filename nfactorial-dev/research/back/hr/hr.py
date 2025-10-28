import requests
import json
from dotenv import load_dotenv
import os

load_dotenv()


LINKEDIN_COOKIE = os.getenv('LINKEDIN_COOKIE')


def make_request(start: int, count: int):
    context = 'ddf5a7d6-3ac2-46d8-9dbb-b0443193a7d4'
    request = '40d139a6-82d5-4caf-a440-8966ba3eb653'
    history = '20529100530'

    url = f"https://www.linkedin.com/talent/search/api/talentRecruiterSearchHits?decoration=%28entityUrn%2ClinkedInMemberProfileUrn~%28entityUrn%2CreferenceUrn%2Canonymized%2CunobfuscatedFirstName%2CunobfuscatedLastName%2CmemberPreferences%28openToNewOpportunities%29%2CcanSendInMail%2CcontactInfo%28primaryEmail%2CweChat%29%2CcurrentPositions*%28company~%2CcompanyName%2Ctitle%2CstartDateOn%2CendDateOn%2Cdescription%2Clocation%2CprofileResume%29%2Ceducations*%28school~%28entityUrn%2Cname%29%2CorganizationUrn~%2CschoolName%2CdegreeName%2CstartDateOn%2CendDateOn%29%2CfirstName%2CfullProfileNotVisible%2CfullProfileNotVisibleReason%2Cheadline%2CindustryName%2ClastName%2Clocation%28displayName%29%2CnetworkDistance%2CnumConnections%2CprivacySettings%28allowConnectionsBrowse%2CshowPremiumSubscriberIcon%29%2CcurrentResumePosition%2CprofilePicture%2CpublicProfileUrl%2Cunlinked%2CvectorProfilePicture%2CworkExperience*%28company~%28entityUrn%2Cindustries%2Cname%29%2CcompanyName%2Ctitle%2CstartDateOn%2CendDateOn%2CprofileResume%29%2ChasProfileVerifications%29%2CrecruitingProfile~%28entityUrn%2Ccandidate%2CcurrentHiringProjectCandidate%28created%2ClastModified%2CentityUrn%2ChiringProject~%28entityUrn%29%2CcandidateHiringState~%2CsourcingChannel~%28entityUrn%2CchannelType%29%29%2ChiddenCandidate%2ChiringContext%2Cnotes*%28candidate%2CchildNotes*%28candidate%2CchildNotes*%2Ccontent%2Ccreated%2CentityUrn%2ChiringContext%2ClastModified%2Cowner~%28entityUrn%2Cprofile~%28entityUrn%2CfirstName%2ClastName%2Cheadline%2CprofilePicture%2CvectorProfilePicture%2CpublicProfileUrl%2CfollowerCount%2CnetworkDistance%2CautomatedActionProfile%29%2CseatRoles%2Cstate%29%2Cproject%2CmessageModified%2Cmessage%2CparentNote%2Cvisibility%2CsourceType%29%2Ccontent%2Ccreated%2CentityUrn%2ChiringContext%2ClastModified%2Cowner~%28entityUrn%2Cprofile~%28entityUrn%2CfirstName%2ClastName%2Cheadline%2CprofilePicture%2CvectorProfilePicture%2CpublicProfileUrl%2CfollowerCount%2CnetworkDistance%2CautomatedActionProfile%29%2CseatRoles%2Cstate%29%2Cproject%2CmessageModified%2Cmessage%2CparentNote%2Cvisibility%2CsourceType%29%2CprofileUrl%2Cprospect%2Ctags*%29%2ChiringProjectRecruitingProfile~%3AhiringProjectRecruitingProfile%28entityUrn%2Ccandidate%2CcurrentHiringProjectCandidate%28entityUrn%2Ccreated%2ClastModified%2CaddedToPipeline%28time%2Cactor~%28profile~%28entityUrn%2CfirstName%2ClastName%2Cheadline%2CprofilePicture%2CvectorProfilePicture%2CpublicProfileUrl%2CfollowerCount%2CnetworkDistance%2CautomatedActionProfile%29%29%29%2ChiringProject~%28entityUrn%2ChiringProjectMetadata%28hiringPipelineEnabled%2Cstate%29%29%2CcandidateHiringState~%2CsourcingChannel~%28entityUrn%2CchannelType%29%29%2ChiddenCandidate%2ChiringContext%2ClastActivity~%28activityType%2Cperformed%28time%2Cactor~%28entityUrn%2CfirstName%2ClastName%2Cheadline%2CprofilePicture%2CvectorProfilePicture%2CpublicProfileUrl%2CfollowerCount%2CnetworkDistance%2CautomatedActionProfile%29%29%2CperformedByViewer%2ChiringActivityData%29%2CsourcingChannel%2CsourcingChannelCandidates*%2C~hiringProjectCandidatesCount%28paging%29%29%2CcandidateInsights%28candidateSearchInsightsUrn~%28positionsInsight%2CyearsOfExperience%2CentityUrn%29%29%2CskillsMatchInsightUrn%2CtopFeatures%28interested%28interestLikelihood%2Cgroups%29%29%29&count={count}&q=recruiterSearch&query=(capSearchSortBy:RELEVANCE,facets:List(TALENT_POOL))&requestParams=(searchContextId:{context},searchRequestId:{request},searchHistoryId:{history},doFacetCounting:true,doFacetDecoration:true,uiOrigin:PAGINATION,reset:List(),resetProfileCustomFields:List())&start={start}"

    payload = {}
    headers = {
        'accept': 'application/json',
        'accept-language': 'en-GB,en-US;q=0.9,en;q=0.8,ru;q=0.7',
        'cookie': LINKEDIN_COOKIE,
        'csrf-token': 'ajax:1925672996817787290',
        'priority': 'u=1, i',
        'referer': 'https://www.linkedin.com/talent/search?searchContextId=f8a94cd5-e538-44ac-b49a-e4f12eb28a34&searchHistoryId=20529100530&searchRequestId=e73b22b1-72ae-470e-b691-e5adcefc9182&start=0&uiOrigin=ADVANCED_SEARCH',
        'sec-ch-ua': '"Google Chrome";v="131", "Chromium";v="131", "Not_A Brand";v="24"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-platform': '"macOS"',
        'sec-fetch-dest': 'empty',
        'sec-fetch-mode': 'cors',
        'sec-fetch-site': 'same-origin',
        'user-agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
        'x-li-lang': 'en_US',
        'x-li-page-instance': 'urn:li:page:d_talent_recruiter_search;iAFofWEbQEyGNqSJGp46Ew==',
        'x-li-pem-metadata': 'Recruiter - Search=hp-recruiter-search-global',
        'x-li-search-context-id': context,
        'x-li-search-history-id': history,
        'x-li-search-request-id': request,
        'x-li-track': '{"clientVersion":"1.6.9378","mpVersion":"1.6.9378","osName":"web","timezoneOffset":5,"timezone":"Asia/Almaty","mpName":"talent-solutions-web","displayDensity":2,"displayWidth":2880,"displayHeight":1800}',
        'x-restli-protocol-version': '2.0.0'
    }

    response = requests.request("GET", url, headers=headers, data=payload)

    if response.status_code == 200:
        response_data = json.loads(response.text)
        print(response_data["paging"])
        return response_data["elements"], response_data["paging"]
    else:
        print(response.text)
        raise ValueError('Something went wrong')


start = 0
count = 100
total = 1000000
filename = 'data-engineer.jsonl'

while start <= total:
    elements, paging = make_request(start, count)
    start += count
    total = paging['total']
    
    with open(filename, 'a') as file:
        for element in elements:
            file.write(json.dumps(element) + '\n')
